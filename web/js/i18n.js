const I18n = {
    currentLang: 'vi',
    translations: {
        vi: {
            'app.title': 'Tonne Studio',
            'nav.dashboard': 'Tổng quan',
            'nav.transcribe': 'Phiên dịch & Lồng tiếng',
            'nav.settings': 'Cài đặt',
            'dashboard.title': 'Tổng quan hệ thống',
            'dashboard.total_downloaded': 'Tổng đã tải',
            'dashboard.success_rate': 'Tỷ lệ thành công',
            'dashboard.storage_used': 'Dung lượng đã dùng',
            'dashboard.recent': 'Tải xuống gần đây',
            'dashboard.quick_download': 'Tải nhanh',
            'dashboard.quick_placeholder': 'Dán link video từ bất kỳ nền tảng nào...',
            'common.empty': 'Chưa có dữ liệu',
            'action.fetch': 'Phân tích',
            'action.download': 'Tải xuống',
            'action.open': 'Mở thư mục',
            'tiktok.placeholder': 'Nhập link video hoặc profile TikTok...',
            'transcribe.select_video': 'Chọn video',
            'transcribe.source_lang': 'Ngôn ngữ gốc',
            'transcribe.target_lang': 'Ngôn ngữ đích (Lồng tiếng)',
            'transcribe.start': 'Phiên dịch + Lồng tiếng',
            'settings.download_path': 'Thư mục lưu trữ',
            'settings.concurrent_downloads': 'Số luồng tải đồng thời',
            'settings.save': 'Lưu cài đặt',
            'cookies.title': 'Cookie nền tảng',
            'cookies.description': 'Kiểm tra định dạng và hạn dùng, hoặc nhập file JSON/Netscape TXT riêng cho từng nền tảng.',
            'cookies.check': 'Kiểm tra',
            'cookies.upload': 'Chọn file',
            'cookies.security_note': 'Ứng dụng chỉ lưu cookie trên máy và không hiển thị giá trị cookie.',
            'cookies.status.ready': 'Sẵn sàng',
            'cookies.status.warning': 'Cần xem lại',
            'cookies.status.expired': 'Đã hết hạn',
            'cookies.status.missing': 'Chưa có',
            'cookies.status.empty': 'File trống',
            'cookies.status.invalid': 'Không hợp lệ',
            'cookies.detail': '{usable}/{total} cookie dùng được',
            'cookies.imported': 'Đã nhập {count} cookie',
            'cookies.no_bridge': 'Không có kết nối API để quản lý cookie',
            'msg.fetch_success': 'Phân tích thành công!',
            'msg.fetch_error': 'Lỗi khi phân tích đường dẫn',
            'msg.download_started': 'Bắt đầu tải xuống...',
            'msg.download_complete': 'Tải xuống hoàn tất!',
            'msg.settings_saved': 'Đã lưu cài đặt',
            'msg.url_not_supported': 'URL không được hỗ trợ',
        },
        en: {
            'app.title': 'Tonne Studio',
            'nav.dashboard': 'Dashboard',
            'nav.transcribe': 'Transcribe & Dub',
            'nav.settings': 'Settings',
            'dashboard.title': 'System Overview',
            'dashboard.total_downloaded': 'Total Downloaded',
            'dashboard.success_rate': 'Success Rate',
            'dashboard.storage_used': 'Storage Used',
            'dashboard.recent': 'Recent Downloads',
            'dashboard.quick_download': 'Quick Download',
            'dashboard.quick_placeholder': 'Paste any video link from any platform...',
            'common.empty': 'No data available',
            'action.fetch': 'Analyze',
            'action.download': 'Download',
            'action.open': 'Open Folder',
            'tiktok.placeholder': 'Enter TikTok video or profile link...',
            'transcribe.select_video': 'Select Video',
            'transcribe.source_lang': 'Source Language',
            'transcribe.target_lang': 'Target Language (Dub)',
            'transcribe.start': 'Transcribe + Dub',
            'settings.download_path': 'Download Directory',
            'settings.concurrent_downloads': 'Concurrent Downloads',
            'settings.save': 'Save Settings',
            'cookies.title': 'Platform Cookies',
            'cookies.description': 'Check format and expiry, or import a separate JSON/Netscape TXT file for each platform.',
            'cookies.check': 'Check',
            'cookies.upload': 'Choose file',
            'cookies.security_note': 'Cookies stay on this device and their values are never displayed.',
            'cookies.status.ready': 'Ready',
            'cookies.status.warning': 'Review',
            'cookies.status.expired': 'Expired',
            'cookies.status.missing': 'Not added',
            'cookies.status.empty': 'Empty file',
            'cookies.status.invalid': 'Invalid',
            'cookies.detail': '{usable}/{total} usable cookies',
            'cookies.imported': 'Imported {count} cookies',
            'cookies.no_bridge': 'API connection is unavailable for cookie management',
            'msg.fetch_success': 'Analysis successful!',
            'msg.fetch_error': 'Error analyzing URL',
            'msg.download_started': 'Download started...',
            'msg.download_complete': 'Download completed!',
            'msg.settings_saved': 'Settings saved',
            'msg.url_not_supported': 'URL not supported',
        }
    },

    init: function() {
        const savedLang = localStorage.getItem('lang');
        if (savedLang) {
            this.currentLang = savedLang;
        }
        this.apply();
        
        const btn = document.getElementById('lang-toggle');
        if(btn) {
            btn.addEventListener('click', () => this.toggle());
        }
    },

    toggle: function() {
        this.currentLang = this.currentLang === 'vi' ? 'en' : 'vi';
        localStorage.setItem('lang', this.currentLang);
        this.apply();
        Utils.showToast(
            this.currentLang === 'vi' ? 'Đã chuyển sang Tiếng Việt' : 'Switched to English', 
            'info'
        );
    },

    apply: function() {
        document.documentElement.lang = this.currentLang;
        const elements = document.querySelectorAll('[data-i18n]');
        elements.forEach(el => {
            const key = el.getAttribute('data-i18n');
            const translation = this.get(key);
            if (translation && translation !== key) {
                if (el.tagName === 'INPUT' && el.type === 'text') {
                    el.placeholder = translation;
                } else {
                    el.innerText = translation;
                }
            }
        });
        
        // Handle placeholder-specific i18n
        const placeholderElements = document.querySelectorAll('[data-i18n-placeholder]');
        placeholderElements.forEach(el => {
            const key = el.getAttribute('data-i18n-placeholder');
            const translation = this.get(key);
            if (translation && translation !== key) {
                el.placeholder = translation;
            }
        });
    },

    get: function(key) {
        return this.translations[this.currentLang][key] || key;
    }
};

window.I18n = I18n;
