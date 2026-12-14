// Keep arbitrary imported dimensions valid and nudge only on explicit user input.
export function attachNumberControl(element, increment) {
  const wrapper = document.createElement('span'); wrapper.className = 'number-control';
  element.before(wrapper); wrapper.append(element);
  const arrows = document.createElement('span'); arrows.className = 'number-arrows';
  wrapper.append(arrows);
  const nudge = direction => {
    if (element.disabled || element.value === '' || !Number.isFinite(element.valueAsNumber)) return;
    let value = Number((element.valueAsNumber + direction * increment).toPrecision(15));
    if (element.min !== '') value = Math.max(Number(element.min), value);
    if (element.max !== '') value = Math.min(Number(element.max), value);
    if (value === element.valueAsNumber) return;
    element.value = String(value);
    element.dispatchEvent(new Event('input', {bubbles: true}));
  };
  for (const [direction, action, symbol] of [[1, 'Increase', '▲'], [-1, 'Decrease', '▼']]) {
    const button = document.createElement('button'); button.type = 'button';
    button.dataset.direction = action; button.dataset.increment = String(increment);
    button.setAttribute('aria-controls', element.id); button.textContent = symbol;
    // Pointer shortcut only: keyboard users nudge with ArrowUp/ArrowDown in the field.
    button.tabIndex = -1;
    const description = `${action} ${element.getAttribute('aria-label')} by ${increment}`;
    button.setAttribute('aria-label', description); button.title = description;
    button.addEventListener('click', () => {nudge(direction); element.focus({preventScroll: true});});
    arrows.append(button);
  }
  element.addEventListener('keydown', event => {
    if (event.key !== 'ArrowUp' && event.key !== 'ArrowDown') return;
    event.preventDefault(); nudge(event.key === 'ArrowUp' ? 1 : -1);
  });
}
