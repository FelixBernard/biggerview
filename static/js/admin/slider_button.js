document.addEventListener('DOMContentLoaded', function() {
    const slider = document.querySelector('.slider');
    const buttons = document.querySelectorAll('.slider-btn');
    const sliderContainer = document.querySelector('.glossy-slider');
    let currentChart = 'line';

    // buttons
    buttons.forEach(button => {
        button.addEventListener('click', function() {
            // width of a button
            const buttonWidth = sliderContainer.clientWidth / buttons.length;

            // position of the slider
            if (this.dataset.chart === 'line') {
                slider.style.left = '5px';
                slider.style.width = `calc(${buttonWidth}px - 10px)`;
            } else {
                slider.style.left = `calc(${buttonWidth}px + 5px)`;
                slider.style.width = `calc(${buttonWidth}px - 10px)`;
            }

            // mark the active button
            buttons.forEach(btn => btn.classList.remove('active'));
            this.classList.add('active');
        });
    });

    // set the width of the slider when the page loads
    window.addEventListener('resize', function() {
        const buttonWidth = sliderContainer.clientWidth / buttons.length;
        if (currentChart === 'line') {
            slider.style.left = '5px';
        } else {
            slider.style.left = `calc(${buttonWidth}px + 5px)`;
        }
        slider.style.width = `calc(${buttonWidth}px - 10px)`;
    });

    // when the page loads
    const buttonWidth = sliderContainer.clientWidth / buttons.length;
    slider.style.width = `calc(${buttonWidth}px - 10px)`;
});