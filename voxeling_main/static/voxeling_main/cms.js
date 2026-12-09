// The YouTube or Vimeo player only loads when the visitor clicks
document.addEventListener("click", (event) => {
    const link = event.target.closest(".cms-video-consent[data-embed-url]");
    if (!link) {
        return;
    }
    event.preventDefault();

    const frame = document.createElement("iframe");
    frame.src = link.dataset.embedUrl;
    frame.title = link.dataset.title;
    frame.allow = "autoplay; encrypted-media; fullscreen; picture-in-picture";
    frame.allowFullscreen = true;
    frame.referrerPolicy = "strict-origin-when-cross-origin";
    link.replaceWith(frame);
    frame.focus();
});

// No carousel autoplay for visitors who prefer reduced motion
if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    document.querySelectorAll(".cms-carousel[data-bs-ride]").forEach((carousel) => {
        carousel.removeAttribute("data-bs-ride");
        carousel.dataset.bsInterval = "false";
    });
}
