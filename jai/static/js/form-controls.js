// Applies Bootstrap form classes to server-rendered Django widgets and sets
// placeholders declared via data-placeholders on the script tag.
document.querySelectorAll('input, textarea, select').forEach(field => field.classList.add('form-control'));
document.querySelectorAll('select').forEach(field => field.classList.add('form-select'));

const placeholders = document.currentScript?.dataset.placeholders;
if (placeholders) {
    JSON.parse(placeholders).forEach(([selector, text]) => {
        const field = document.querySelector(selector);
        if (field) field.placeholder = text;
    });
}
