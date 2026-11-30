document.addEventListener('DOMContentLoaded', function() {
    const darkModeToggle = document.getElementById('darkModeToggle');
    const body = document.body;

    // Cek preferensi dark mode dari localStorage (jika ada)
    const isDarkMode = localStorage.getItem('darkMode') === 'enabled';

    // Set dark mode sesuai preferensi
    if (isDarkMode) {
        body.classList.add('dark-mode');
        darkModeToggle.checked = true;
    }

    // Tambahkan event listener untuk toggle
    darkModeToggle.addEventListener('change', function() {
        body.classList.toggle('dark-mode');

        // Simpan preferensi ke localStorage
        if (body.classList.contains('dark-mode')) {
            localStorage.setItem('darkMode', 'enabled');
        } else {
            localStorage.setItem('darkMode', 'disabled');
        }
    });
});