const Theme = {
    init: function() {
        const savedTheme = localStorage.getItem('theme') || 'light';
        this.setTheme(savedTheme);

        const btn = document.getElementById('theme-toggle');
        if(btn) {
            btn.addEventListener('click', () => this.toggle());
        }
    },

    toggle: function() {
        const currentTheme = document.documentElement.getAttribute('data-theme');
        const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
        this.setTheme(newTheme);
    },

    setTheme: function(theme) {
        document.documentElement.setAttribute('data-theme', theme);
        localStorage.setItem('theme', theme);
        
        const btn = document.getElementById('theme-toggle');
        if(btn) {
            btn.innerHTML = theme === 'dark' 
                ? '<i class="fa-regular fa-sun"></i>' 
                : '<i class="fa-regular fa-moon"></i>';
        }
    }
};

window.Theme = Theme;
