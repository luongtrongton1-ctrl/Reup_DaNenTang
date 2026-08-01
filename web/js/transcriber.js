const Transcriber = {
    selectedVideoPath: null,

    init: function() {
        const btnSelect = document.getElementById('btn-select-video');
        const btnStart = document.getElementById('btn-start-dub');
        const btnTranscribeOnly = document.getElementById('btn-transcribe-only');

        if (btnSelect) {
            btnSelect.addEventListener('click', () => this.selectVideo());
        }
        
        if (btnStart) {
            btnStart.addEventListener('click', () => this.startDubbing());
        }

        if (btnTranscribeOnly) {
            btnTranscribeOnly.addEventListener('click', () => this.startTranscribeOnly());
        }
    },

    selectVideo: async function() {
        if (window.pywebview && window.pywebview.api) {
            try {
                const response = await window.pywebview.api.select_video_file();
                if (response && response.status === 'success' && response.file_path) {
                    this.selectedVideoPath = response.file_path;
                    const pathEl = document.getElementById('selected-video-path');
                    if (pathEl) {
                        // Show just the filename
                        const filename = response.file_path.split(/[/\\]/).pop();
                        pathEl.innerText = filename;
                        pathEl.title = response.file_path;
                    }
                    Utils.showToast('Đã chọn video: ' + response.file_path.split(/[/\\]/).pop(), 'success');
                }
            } catch (e) {
                console.error('File dialog error:', e);
                Utils.showToast('Lỗi mở file dialog', 'error');
            }
        } else {
            // Mock for browser testing
            this.selectedVideoPath = "/Users/test/Videos/sample_video.mp4";
            document.getElementById('selected-video-path').innerText = "sample_video.mp4";
            Utils.showToast('Mock: Đã chọn video', 'info');
        }
    },

    startTranscribeOnly: async function() {
        if (!this.selectedVideoPath) {
            Utils.showToast('Vui lòng chọn video trước', 'warning');
            return;
        }

        const sourceLang = document.getElementById('source-lang').value;
        const btn = document.getElementById('btn-transcribe-only');
        
        this.showProgress();
        if (btn) btn.disabled = true;

        if (window.pywebview && window.pywebview.api) {
            try {
                await window.pywebview.api.transcribe_video(this.selectedVideoPath, sourceLang);
                // Results will come via transcribe-complete event
            } catch (e) {
                Utils.showToast('Lỗi phiên dịch: ' + e.message, 'error');
                if (btn) btn.disabled = false;
            }
        } else {
            // Mock transcription
            let progress = 0;
            const steps = ['Đang tách audio...', 'Đang tải model...', 'Đang phiên dịch...', 'Đang hoàn tất...'];
            const interval = setInterval(() => {
                progress += 3;
                const stepIdx = Math.min(Math.floor(progress / 25), 3);
                this.updateProgress(progress, steps[stepIdx]);
                
                if (progress >= 100) {
                    clearInterval(interval);
                    this.updateProgress(100, 'Hoàn tất!');
                    
                    // Show mock SRT
                    const srtContainer = document.getElementById('srt-result-container');
                    const srtText = document.getElementById('srt-result-text');
                    if (srtContainer && srtText) {
                        srtContainer.classList.remove('hidden');
                        srtText.value = "1\n00:00:00,000 --> 00:00:05,000\nĐây là nội dung mẫu từ video\n\n2\n00:00:05,000 --> 00:00:10,000\nPhiên dịch tự động bằng Whisper AI";
                    }
                    Utils.showToast('Phiên dịch hoàn tất!', 'success');
                    if (btn) btn.disabled = false;
                }
            }, 200);
        }
    },

    startDubbing: async function() {
        if (!this.selectedVideoPath) {
            Utils.showToast('Vui lòng chọn video trước', 'warning');
            return;
        }

        const targetLang = document.getElementById('target-lang').value;
        const btnStart = document.getElementById('btn-start-dub');
        
        this.showProgress();
        if (btnStart) btnStart.disabled = true;

        if (window.pywebview && window.pywebview.api) {
            try {
                await window.pywebview.api.dub_video(this.selectedVideoPath, targetLang);
                // Results will come via dub-complete event
            } catch (e) {
                Utils.showToast('Lỗi lồng tiếng: ' + e.message, 'error');
                if (btnStart) btnStart.disabled = false;
            }
        } else {
            // Mock dubbing
            let progress = 0;
            const steps = ['Đang tách audio...', 'Đang phiên dịch...', 'Đang dịch thuật...', 'Đang tạo giọng nói...', 'Đang ghép video...'];
            
            const interval = setInterval(() => {
                progress += 2;
                const stepIdx = Math.min(Math.floor(progress / 20), 4);
                this.updateProgress(progress, steps[stepIdx]);
                
                if (progress >= 100) {
                    clearInterval(interval);
                    this.updateProgress(100, 'Hoàn tất!');
                    Utils.showToast('Lồng tiếng hoàn tất!', 'success');
                    if (btnStart) btnStart.disabled = false;
                }
            }, 300);
        }
    },

    showProgress: function() {
        const container = document.getElementById('dub-progress-container');
        if (container) {
            container.classList.remove('hidden');
            this.updateProgress(0, 'Đang chuẩn bị...');
        }
    },

    updateProgress: function(percent, status) {
        const bar = document.getElementById('dub-progress-bar');
        const textPercent = document.getElementById('dub-percent');
        const textStatus = document.getElementById('dub-status');

        if (bar) {
            bar.style.width = `${percent}%`;
            if (percent >= 100) bar.classList.add('completed');
            else bar.classList.remove('completed');
        }
        if (textPercent) textPercent.innerText = `${Math.round(percent)}%`;
        if (textStatus) textStatus.innerText = status || '';
    }
};

window.Transcriber = Transcriber;
