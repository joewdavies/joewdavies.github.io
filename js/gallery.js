const viewer = document.querySelector('.viewer');

if (viewer) {
  const links = Array.from(document.querySelectorAll('.maps a'));
  const media = viewer.querySelector('.viewer-media');
  let index = 0;

  const show = i => {
    index = (i + links.length) % links.length;
    const link = links[index];
    const thumb = link.querySelector('img');
    const isVideo = link.href.endsWith('.mp4');
    const el = document.createElement(isVideo ? 'video' : 'img');
    if (isVideo) {
      Object.assign(el, { controls: true, loop: true, muted: true, playsInline: true, poster: thumb.src });
      el.autoplay = !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      el.setAttribute('aria-label', thumb.alt);
    } else {
      el.alt = thumb.alt;
    }
    el.src = link.href;
    media.replaceChildren(el);
    viewer.querySelector('.viewer-title').textContent = link.nextElementSibling.textContent;
    viewer.querySelector('.viewer-note').textContent = link.dataset.note || '';
    viewer.querySelector('.viewer-count').textContent = `${index + 1} / ${links.length}`;
  };

  links.forEach((link, i) => link.addEventListener('click', e => {
    if (e.ctrlKey || e.metaKey || e.shiftKey) return; // let people open the file in a new tab
    e.preventDefault();
    show(i);
    viewer.showModal();
  }));

  viewer.querySelector('.prev').addEventListener('click', () => show(index - 1));
  viewer.querySelector('.next').addEventListener('click', () => show(index + 1));
  viewer.querySelector('.close').addEventListener('click', () => viewer.close());
  viewer.addEventListener('close', () => media.replaceChildren()); // stops the video
  viewer.addEventListener('keydown', e => {
    if (e.target.tagName === 'VIDEO') return; // arrows seek there
    if (e.key === 'ArrowRight') show(index + 1);
    else if (e.key === 'ArrowLeft') show(index - 1);
  });
}
