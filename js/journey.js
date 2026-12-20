const townMap = document.querySelector('.town-map');

if (townMap) {
  // EPSG:3035 extent of images/journey/map.png, as in tools/make-map.py
  const X0 = 2500000, Y1 = 4400000, WIDTH = 3500000, HEIGHT = 3000000;
  const trainer = townMap.querySelector('.trainer');
  const places = Array.from(document.querySelectorAll('.place'), el => ({
    el,
    left: (el.dataset.x - X0) / WIDTH,
    top: (Y1 - el.dataset.y) / HEIGHT,
  }));

  const moveTo = (el, place) => {
    el.style.left = `${place.left * 100}%`;
    el.style.top = `${place.top * 100}%`;
  };

  places.forEach(place => {
    const marker = document.createElement('span');
    marker.className = `marker ${place.el.classList.contains('study') ? 'study' : 'work'}`;
    moveTo(marker, place);
    townMap.append(marker);
    place.el.addEventListener('toggle', () => { if (place.el.open) moveTo(trainer, place); });
  });

  moveTo(trainer, places.find(place => place.el.open) || places[0]);
  trainer.hidden = false;

  // Cardiff and Exeter are too close together to tap, so a click picks the nearest place
  townMap.addEventListener('click', e => {
    const box = townMap.getBoundingClientRect();
    const distance = place => Math.hypot(
      e.clientX - box.left - place.left * box.width,
      e.clientY - box.top - place.top * box.height);
    places.reduce((a, b) => (distance(b) < distance(a) ? b : a)).el.open = true;
  });
}
