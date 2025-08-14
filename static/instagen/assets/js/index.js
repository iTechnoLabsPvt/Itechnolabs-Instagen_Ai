document.addEventListener("DOMContentLoaded", function() {
    const messages = document.querySelectorAll('.message');

    messages.forEach(message => {
        setTimeout(() => {
            message.remove();
        }, 5000); // 5 seconds
    });
});


