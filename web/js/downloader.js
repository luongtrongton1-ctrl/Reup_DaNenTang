const Downloader = {
    // Map backend taskId -> frontend cardId
    taskMap: {},

    init: function() {
        const forms = document.querySelectorAll('.downloader-form');
        forms.forEach(form => {
            form.addEventListener('submit', (e) => this.handleFetch(e));
        });
    },

    handleFetch: async function(e) {
        e.preventDefault();
        const form = e.target;
        let platform = form.getAttribute('data-platform');
        const input = form.querySelector('.input-field');
        const url = input.value.trim();
        const btn = form.querySelector('button');
        
        // Platform alias: HTML uses 'xiaohongshu' but backend uses 'rednote'
        const backendPlatform = platform === 'xiaohongshu' ? 'rednote' : platform;
        const resultsContainer = document.getElementById(`${platform}-results`);

        if (!url) return;

        // UI Loading state
        const originalBtnContent = btn.innerHTML;
        btn.innerHTML = `<div class="spinner"></div> <span>Đang xử lý...</span>`;
        btn.disabled = true;

        try {
            if (window.pywebview && window.pywebview.api) {
                const detectResult = await window.pywebview.api.detect_url(url);
                if (detectResult && detectResult.is_profile) {
                    const limit = 10; // Default limit
                    const result = await window.pywebview.api.crawl_profile(url, limit);
                    if (result && result.status === 'started') {
                        Utils.showToast('Bắt đầu lấy danh sách video từ profile...', 'success');
                        // Add dummy card to show crawl progress
                        const cardId = 'crawl-' + Date.now();
                        this.taskMap[result.taskId] = cardId;
                        this.renderCrawlCard(url, resultsContainer, cardId);
                    } else {
                        Utils.showToast('Không thể crawl profile', 'error');
                    }
                } else {
                    const result = await window.pywebview.api.get_video_info(url);
                    
                    if (result && result.status === 'success' && result.data) {
                        this.renderVideoCard(result.data, resultsContainer, url);
                        Utils.showToast(I18n.get('msg.fetch_success'), 'success');
                    } else {
                        const errorMsg = result && result.message ? result.message : 'Không thể phân tích URL';
                        Utils.showToast(errorMsg, 'error');
                    }
                }
            } else {
                // Mock data for UI testing in browser
                await new Promise(r => setTimeout(r, 1000));
                const mockInfo = {
                    id: 'mock_' + Date.now(),
                    title: `Sample Video from ${platform}`,
                    uploader: '@sample_creator',
                    like_count: 125000,
                    comment_count: 3400,
                    repost_count: 1200,
                    view_count: 500000,
                    thumbnail: '',
                    duration: 45,
                    platform: platform
                };
                this.renderVideoCard(mockInfo, resultsContainer, url);
                Utils.showToast(I18n.get('msg.fetch_success'), 'success');
            }
        } catch (error) {
            console.error('Fetch error:', error);
            Utils.showToast(I18n.get('msg.fetch_error'), 'error');
        } finally {
            btn.innerHTML = originalBtnContent;
            btn.disabled = false;
        }
    },

    renderCrawlCard: function(url, container, cardId) {
        const html = `
            <div class="card video-card" id="${cardId}">
                <div class="video-card-inner">
                    <div class="video-info-area">
                        <h3 class="video-title">Profile Crawl: ${url}</h3>
                        <div class="progress-container" id="prog-cont-${cardId}">
                            <div class="progress-bar" id="prog-bar-${cardId}"></div>
                        </div>
                        <div class="text-sm text-muted mt-1" id="prog-text-${cardId}">Đang bắt đầu...</div>
                    </div>
                </div>
            </div>
        `;
        container.insertAdjacentHTML('afterbegin', html);
    },

    renderVideoCard: function(info, container, url) {
        const cardId = 'vc-' + Date.now();
        
        // Safely access metadata
        const title = info.title || 'Untitled Video';
        const author = info.uploader || info.author || 'Unknown';
        const likes = Utils.formatNumber(info.like_count || info.likes || 0);
        const comments = Utils.formatNumber(info.comment_count || info.comments || 0);
        const shares = Utils.formatNumber(info.repost_count || info.shares || 0);
        const views = Utils.formatNumber(info.view_count || 0);
        const duration = Utils.formatDuration(info.duration || 0);
        const thumbnail = info.thumbnail || '';
        const platform = info.platform || 'unknown';
        
        // Platform badge colors
        const platformColors = {
            tiktok: '#ff0050',
            douyin: '#fe2c55',
            rednote: '#ff2442',
            instagram: '#e4405f',
            facebook: '#1877f2'
        };
        const badgeColor = platformColors[platform] || '#6366f1';

        const html = `
            <div class="card video-card" id="${cardId}">
                <div class="video-card-inner">
                    ${thumbnail ? 
                        `<div class="video-thumbnail-wrap">
                            <img src="${thumbnail}" class="video-thumbnail" alt="Thumbnail" onerror="this.style.display='none'">
                            <span class="video-duration-badge">${duration}</span>
                        </div>` : 
                        `<div class="video-thumbnail-wrap video-thumb-placeholder">
                            <i class="fa-solid fa-video" style="font-size:2rem;color:var(--text-muted)"></i>
                            <span class="video-duration-badge">${duration}</span>
                        </div>`
                    }
                    <div class="video-info-area">
                        <div style="display:flex;align-items:center;gap:8px;margin-bottom:4px">
                            <span class="platform-badge" style="background:${badgeColor}">${platform}</span>
                        </div>
                        <h3 class="video-title">${title}</h3>
                        <div class="video-author">${author}</div>
                        
                        <div class="video-stats">
                            <span><i class="fa-solid fa-heart"></i> ${likes}</span>
                            <span><i class="fa-solid fa-comment"></i> ${comments}</span>
                            <span><i class="fa-solid fa-share"></i> ${shares}</span>
                            <span><i class="fa-solid fa-eye"></i> ${views}</span>
                        </div>

                        <div class="progress-container hidden" id="prog-cont-${cardId}">
                            <div class="progress-bar" id="prog-bar-${cardId}"></div>
                        </div>
                        <div class="text-sm text-muted mt-1 hidden" id="prog-text-${cardId}"></div>

                        <div class="video-actions">
                            <button class="btn btn-primary btn-sm" onclick="Downloader.startDownload('${url}', '${cardId}')">
                                <i class="fa-solid fa-download"></i> ${I18n.get('action.download')}
                            </button>
                            <button class="btn btn-secondary btn-sm" onclick="Downloader.openFolder()">
                                <i class="fa-solid fa-folder-open"></i> ${I18n.get('action.open')}
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        `;

        container.insertAdjacentHTML('afterbegin', html);
    },

    startDownload: async function(url, cardId) {
        const progCont = document.getElementById(`prog-cont-${cardId}`);
        const progText = document.getElementById(`prog-text-${cardId}`);

        if (progCont) progCont.classList.remove('hidden');
        if (progText) {
            progText.classList.remove('hidden');
            progText.innerText = 'Đang bắt đầu...';
        }

        Utils.showToast(I18n.get('msg.download_started'), 'info');

        if (window.pywebview && window.pywebview.api) {
            try {
                const result = await window.pywebview.api.download_video(url);
                if (result && result.taskId) {
                    // Map backend taskId to frontend cardId
                    this.taskMap[result.taskId] = cardId;
                }
            } catch (e) {
                console.error('Download error:', e);
                Utils.showToast('Error initiating download: ' + e.message, 'error');
            }
        } else {
            // Mock download progress for UI testing
            let progress = 0;
            const interval = setInterval(() => {
                progress += Math.random() * 8 + 2;
                if (progress > 100) progress = 100;
                this.updateProgress(cardId, progress, progress >= 100 ? 'Hoàn tất' : 'Đang tải...', '');
                if (progress >= 100) {
                    clearInterval(interval);
                    Utils.showToast(I18n.get('msg.download_complete'), 'success');
                }
            }, 300);
        }
    },

    updateProgress: function(taskId, percent, status, speed) {
        // Resolve taskId to cardId if needed
        const cardId = this.taskMap[taskId] || taskId;
        
        const bar = document.getElementById(`prog-bar-${cardId}`);
        const text = document.getElementById(`prog-text-${cardId}`);
        const cont = document.getElementById(`prog-cont-${cardId}`);

        if (cont) cont.classList.remove('hidden');
        if (bar) {
            bar.style.width = `${Math.min(percent, 100)}%`;
            if (percent >= 100) {
                bar.classList.add('completed');
            }
        }
        if (text) {
            text.classList.remove('hidden');
            const speedStr = speed ? ` (${speed})` : '';
            text.innerText = `${status || ''} - ${Math.round(percent)}%${speedStr}`;
        }
    },

    openFolder: async function() {
        if (window.pywebview && window.pywebview.api) {
            await window.pywebview.api.open_folder();
        }
    },

    getPlatformColor: function(platform) {
        const colors = {
            tiktok: '#ff0050',
            douyin: '#fe2c55',
            rednote: '#ff2442',
            xiaohongshu: '#ff2442',
            instagram: '#e4405f',
            facebook: '#1877f2'
        };
        return colors[platform] || '#6366f1';
    }
};

window.Downloader = Downloader;
