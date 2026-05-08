// Static fixture for the visual-module contract test. This module deliberately
// does NOT touch document, window, or any browser global — it only uses the
// container argument's properties. It demonstrates the shape every generated
// `frontend/visuals/paragraph-NN.js` must satisfy.
//
// The test in tests/visuals.test.js imports this and calls init() with a fake
// container to verify the contract.

export function init(container) {
  // Trivial work: clear and append a marker so we can tell init ran.
  container.innerHTML = "";
  let mounted = true;

  const fakeListener = () => {};
  if (typeof container.addEventListener === "function") {
    container.addEventListener("click", fakeListener);
  }

  return function cleanup() {
    mounted = false;
    if (typeof container.removeEventListener === "function") {
      container.removeEventListener("click", fakeListener);
    }
    container.innerHTML = "";
    return mounted;
  };
}
