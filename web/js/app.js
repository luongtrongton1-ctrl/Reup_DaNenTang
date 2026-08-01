const App = {
    init: function() {
        // Initialize modules
        I18n.init();
        Theme.init();
        Router.init();
        Downloader.init();
        Transcriber.init();

        this.bindSettingsEvents();
        this.bindQuickDownload();
        this.setupEventListeners();
    },

    bindQuickDownload: function() {
        const form = document.getElementById('quick-download-form');
        if (form) {
            form.addEventListener('submit', (e) => {
                e.preventDefault();
                const input = document.getElementById('quick-url-input');
                const url = input.value.trim();
                if (!url) return;

                // Detect platform and switch to correct tab
                if (window.pywebview && window.pywebview.api) {
                    window.pywebview.api.detect_url(url).then(result => {
                        if (result && result.supported) {
                            // Fill the platform's form and switch tab
                            Router.switchTab(result.platform === 'rednote' ? 'xiaohongshu' : result.platform);
                            const platformForm = document.querySelector(`.downloader-form[data-platform="${result.platform === 'rednote' ? 'xiaohongshu' : result.platform}"]`);
                            if (platformForm) {
                                const platformInput = platformForm.querySelector('.input-field');
                                if (platformInput) {
                                    platformInput.value = url;
                                    platformForm.dispatchEvent(new Event('submit'));
                                }
                            }
                        } else {
                            Utils.showToast('URL không được hỗ trợ', 'warning');
                        }
                    });
                } else {
                    Utils.showToast('Không có kết nối API', 'warning');
                }
            });
        }
    },

    bindSettingsEvents: function() {
        const btnSave = document.getElementById('btn-save-settings');
        const btnBrowse = document.getElementById('btn-browse-path');
        const btnOpenFolder = document.getElementById('btn-open-download-folder');
        const btnRefreshCookies = document.getElementById('btn-refresh-cookies');

        if (btnSave) {
            btnSave.addEventListener('click', async () => {
                const download_dir = document.getElementById('setting-download-dir').value;
                const whisper_model = document.getElementById('setting-whisper-model').value;
                const max_concurrent = document.getElementById('setting-max-concurrent').value;
                
                if (window.pywebview && window.pywebview.api) {
                    const result = await window.pywebview.api.save_settings({ 
                        download_dir, 
                        whisper_model, 
                        max_concurrent: parseInt(max_concurrent)
                    });
                    if (result && result.status === 'success') {
                        Utils.showToast(I18n.get('msg.settings_saved'), 'success');
                    }
                } else {
                    Utils.showToast(I18n.get('msg.settings_saved'), 'success');
                }
            });
        }

        if (btnBrowse) {
            btnBrowse.addEventListener('click', async () => {
                if (window.pywebview && window.pywebview.api) {
                    const response = await window.pywebview.api.select_folder();
                    if (response && response.status === 'success' && response.folder_path) {
                        document.getElementById('setting-download-dir').value = response.folder_path;
                    }
                }
            });
        }

        if (btnOpenFolder) {
            btnOpenFolder.addEventListener('click', async () => {
                if (window.pywebview && window.pywebview.api) {
                    await window.pywebview.api.open_folder();
                }
            });
        }

        if (btnRefreshCookies) {
            btnRefreshCookies.addEventListener('click', () => this.loadCookieStatuses());
        }

        document.querySelectorAll('.btn-upload-cookie').forEach(btn => {
            btn.addEventListener('click', async () => {
                if (!window.pywebview || !window.pywebview.api) {
                    Utils.showToast(I18n.get('cookies.no_bridge'), 'warning');
                    return;
                }

                const platform = btn.getAttribute('data-cookie-platform');
                const originalContent = btn.innerHTML;
                btn.disabled = true;
                btn.innerHTML = '<div class="spinner"></div>';
                try {
                    const result = await window.pywebview.api.select_cookie_file(platform);
                    if (result && result.status === 'success') {
                        const message = I18n.get('cookies.imported')
                            .replace('{count}', result.imported || 0);
                        Utils.showToast(message, 'success');
                        await this.loadCookieStatuses();
                    } else if (result && result.status !== 'cancelled') {
                        Utils.showToast(result.message || I18n.get('cookies.status.invalid'), 'error');
                    }
                } catch (error) {
                    console.error('Cookie import failed:', error);
                    Utils.showToast(I18n.get('cookies.status.invalid'), 'error');
                } finally {
                    btn.disabled = false;
                    btn.innerHTML = originalContent;
                    I18n.apply();
                }
            });
        });
    },

    loadCookieStatuses: async function() {
        if (!window.pywebview || !window.pywebview.api) return;
        try {
            const statuses = await window.pywebview.api.get_cookie_statuses();
            Object.keys(statuses || {}).forEach(platform => {
                this.renderCookieStatus(platform, statuses[platform]);
            });
        } catch (error) {
            console.error('Failed to load cookie statuses:', error);
            Utils.showToast(I18n.get('cookies.status.invalid'), 'error');
        }
    },

    renderCookieStatus: function(platform, info) {
        const row = document.querySelector(`[data-cookie-row="${platform}"]`);
        if (!row || !info) return;

        const status = info.status || 'invalid';
        const badge = row.querySelector('.cookie-status');
        const detail = row.querySelector('.cookie-detail');
        if (badge) {
            badge.setAttribute('data-status', status);
            badge.textContent = I18n.get(`cookies.status.${status}`);
        }
        if (detail) {
            let text = I18n.get('cookies.detail')
                .replace('{usable}', info.usable || 0)
                .replace('{total}', info.total || 0);
            if (info.expired) {
                text += I18n.currentLang === 'vi'
                    ? ` · ${info.expired} hết hạn`
                    : ` · ${info.expired} expired`;
            }
            detail.textContent = text;
        }
    },

    loadInitialData: async function() {
        if (!window.pywebview || !window.pywebview.api) return;
        
        try {
            // Load settings
            const settings = await window.pywebview.api.get_settings();
            if (settings) {
                const dirEl = document.getElementById('setting-download-dir');
                const modelEl = document.getElementById('setting-whisper-model');
                const concurrentEl = document.getElementById('setting-max-concurrent');
                
                if (dirEl && settings.download_dir) dirEl.value = settings.download_dir;
                if (modelEl && settings.whisper_model) modelEl.value = settings.whisper_model;
                if (concurrentEl && settings.max_concurrent) concurrentEl.value = settings.max_concurrent;
            }

            await this.loadCookieStatuses();
            
            // Load stats
            const stats = await window.pywebview.api.get_stats();
            if (stats) {
                const totalEl = document.getElementById('stat-total-dl');
                const rateEl = document.getElementById('stat-success-rate');
                const storageEl = document.getElementById('stat-storage');
                
                if (totalEl) totalEl.innerText = stats.total_downloads || 0;
                if (rateEl) rateEl.innerText = stats.success_rate || '0%';
                if (storageEl) storageEl.innerText = stats.storage_used || '0 B';
            }
            
            // Load recent history
            const history = await window.pywebview.api.get_download_history();
            if (history && history.length > 0) {
                const list = document.getElementById('recent-downloads-list');
                if (list) {
                    list.innerHTML = '';
                    history.slice(-5).reverse().forEach(item => {
                        const title = item.title || item.url || 'Video';
                        const platform = item.platform || 'unknown';
                        const date = item.timestamp ? new Date(item.timestamp * 1000).toLocaleDateString('vi-VN') : '';
                        
                        list.innerHTML += `
                            <div class="recent-item">
                                <div class="recent-item-info">
                                    <span class="platform-badge" style="background:${Downloader.getPlatformColor(platform)};font-size:0.6rem">${platform}</span>
                                    <span class="font-medium text-sm truncate">${title}</span>
                                </div>
                                <span class="text-xs text-muted">${date}</span>
                            </div>
                        `;
                    });
                }
            }
        } catch (e) {
            console.error("Failed to load initial data:", e);
        }
    },

    setupEventListeners: function() {
        // Download events
        window.addEventListener('download-progress', (e) => {
            const { taskId, progress, status, speed } = e.detail;
            Downloader.updateProgress(taskId, progress || 0, status || 'Đang tải...', speed || '');
        });

        window.addEventListener('download-complete', (e) => {
            const { taskId } = e.detail;
            Utils.showToast(I18n.get('msg.download_complete'), 'success');
            Downloader.updateProgress(taskId, 100, 'Hoàn tất!', '');
            this.loadInitialData(); // Refresh dashboard stats
        });

        window.addEventListener('download-error', (e) => {
            const { taskId, error } = e.detail;
            Utils.showToast(`Lỗi: ${error}`, 'error');
            Downloader.updateProgress(taskId, 0, 'Lỗi', '');
        });

        // Dub events
        window.addEventListener('dub-progress', (e) => {
            const { progress, status } = e.detail;
            Transcriber.updateProgress(progress || 0, status || 'Đang xử lý...');
        });

        window.addEventListener('dub-complete', (e) => {
            Transcriber.updateProgress(100, 'Hoàn tất!');
            Utils.showToast('Lồng tiếng hoàn tất!', 'success');
            const btn = document.getElementById('btn-start-dub');
            if (btn) btn.disabled = false;
        });

        window.addEventListener('dub-error', (e) => {
            const { error } = e.detail;
            Transcriber.updateProgress(0, 'Lỗi');
            Utils.showToast(`Lỗi lồng tiếng: ${error || 'Unknown'}`, 'error');
            const btn = document.getElementById('btn-start-dub');
            if (btn) btn.disabled = false;
        });

        // Transcribe events
        window.addEventListener('transcribe-progress', (e) => {
            const { progress, status } = e.detail;
            Transcriber.updateProgress(progress || 0, status || 'Đang phiên dịch...');
        });

        window.addEventListener('transcribe-complete', (e) => {
            const { srt_content, srt_path, language } = e.detail;
            Transcriber.updateProgress(100, `Hoàn tất! (${language || 'auto'})`);
            
            // Show SRT result
            const srtContainer = document.getElementById('srt-result-container');
            const srtText = document.getElementById('srt-result-text');
            if (srtContainer && srtText && srt_content) {
                srtContainer.classList.remove('hidden');
                srtText.value = srt_content;
            }
            Utils.showToast('Phiên dịch hoàn tất!', 'success');
            
            const btn = document.getElementById('btn-transcribe-only');
            if (btn) btn.disabled = false;
        });

        window.addEventListener('transcribe-error', (e) => {
            const { message } = e.detail;
            Transcriber.updateProgress(0, 'Lỗi');
            Utils.showToast(`Lỗi phiên dịch: ${message || 'Unknown'}`, 'error');
            const btn = document.getElementById('btn-transcribe-only');
            if (btn) btn.disabled = false;
        });

        // Crawl events
        window.addEventListener('crawl-complete', (e) => {
            const { taskId, videos, found } = e.detail;
            Utils.showToast(`Tìm thấy ${found || 0} video từ profile!`, 'success');
            Downloader.updateProgress(taskId, 100, `Tìm thấy ${found} video`, '');
            
            // TODO: render video list for batch download
        });

        window.addEventListener('crawl-error', (e) => {
            const { taskId, error } = e.detail;
            Utils.showToast(`Lỗi crawl: ${error}`, 'error');
            Downloader.updateProgress(taskId, 0, 'Lỗi', '');
        });

        // Batch events
        window.addEventListener('batch-progress', (e) => {
            const { current, total, url } = e.detail;
            const pct = (current / total) * 100;
            Utils.showToast(`Đang tải ${current}/${total}...`, 'info');
        });

        window.addEventListener('batch-complete', (e) => {
            const { total, completed, failed } = e.detail;
            Utils.showToast(`Batch hoàn tất: ${completed}/${total} thành công, ${failed} lỗi`, 'success');
            this.loadInitialData();
        });
    }
};

// Guard against duplicate initialization
let _appInitialized = false;

// Wait for pywebview to inject API
window.addEventListener('pywebviewready', () => {
    if (!_appInitialized) {
        _appInitialized = true;
        App.init();
        App.loadInitialData();
    }
});

// Fallback if not in pywebview after 1 second
setTimeout(() => {
    if (!_appInitialized && !window.pywebview) {
        _appInitialized = true;
        App.init();
    }
}, 1000);
