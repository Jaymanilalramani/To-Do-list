document.addEventListener('keydown', (e) => {
    if (e.key === 'a') window.location.href = '/polls/add/';
    if (e.key === 'd') document.querySelector('.task-checkbox:checked')?.closest('.col')?.querySelector('.btn-outline-danger')?.click();
    if (e.key === '/') document.querySelector('input[name="q"]')?.focus();
    if (e.key === 't') document.querySelector('[href*="toggle-theme"]')?.click();
});