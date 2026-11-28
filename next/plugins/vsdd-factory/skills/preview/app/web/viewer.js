// The canvas: the drawing of this page, rendered with the vendored
// Excalidraw build, and one save message 500 ms after the last change
// (plan preview.md 3.3, D1; test 19). A plain script: the globals are the
// UMD builds above.
(function() {
  const name = window.__SCREEN_NAME__;
  const drawingUrl = window.__DRAWING_URL__;

  function sendDrawing(serialized) {
    let json;
    try {
      json = JSON.parse(serialized);
    } catch {
      return;
    }
    if (window.preview) window.preview.send({ type: 'drawing', name: name, json: json });
  }

  let timer = null;
  function scheduleSave(elements, appState, files) {
    if (timer !== null) clearTimeout(timer);
    timer = setTimeout(() => {
      timer = null;
      sendDrawing(ExcalidrawLib.serializeAsJSON(elements, appState, files, 'local'));
    }, 500);
  }

  fetch(drawingUrl)
    .then((response) => response.text())
    .then((text) => JSON.parse(text))
    .then((data) => {
      const appState = data.appState && typeof data.appState === 'object' ? data.appState : {};
      const element = React.createElement(ExcalidrawLib.Excalidraw, {
        initialData: {
          elements: Array.isArray(data.elements) ? data.elements : [],
          appState: appState,
          files: data.files && typeof data.files === 'object' ? data.files : {},
        },
        onChange: (elements, appState2, files) => scheduleSave(elements, appState2, files),
      });
      ReactDOM.render(element, document.getElementById('canvas'));
    })
    .catch(() => {
      // a drawing the page cannot read: the canvas stays empty; the file
      // itself is unaffected
    });
})();
