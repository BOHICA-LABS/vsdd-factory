# Writing a screen

The server shows the newest file in `screen_dir`. Decide per-question, not per-session: the test
is **would the person understand this better by seeing it than reading it?**

Use the browser for content that is itself visual: UI mockups, wireframes, layouts, architecture
diagrams, side-by-side visual comparisons, design polish, spatial relationships. Use the terminal
for content that is text: requirements and scope questions, conceptual choices described in words,
tradeoff lists, clarifying questions. A question *about* a UI topic is not automatically a visual
question: "What does this feature mean?" is conceptual — use the terminal. "Which of these layouts
feels right?" is visual — use the browser.

## Fragments and full documents

Write a **fragment** by default: just the content, no `<html>`, no CSS, no scripts. The server
wraps it in a frame that provides the header, the theme, the selection indicator and every class
below. Write a full document (one starting `<!doctype` or `<html`) only when you need complete
control of the page; it is served as written, with the helper added.

```html
<h2>Which layout works better?</h2>
<p class="subtitle">Consider readability and visual hierarchy</p>

<div class="options">
  <div class="option" data-choice="a" onclick="toggleSelect(this)">
    <div class="letter">A</div>
    <div class="content">
      <h3>Single Column</h3>
      <p>Clean, focused reading experience</p>
    </div>
  </div>
  <div class="option" data-choice="b" onclick="toggleSelect(this)">
    <div class="letter">B</div>
    <div class="content">
      <h3>Two Column</h3>
      <p>Sidebar navigation with main content</p>
    </div>
  </div>
</div>
```

## The classes of the frame

**Options (A/B/C choices).** One `data-choice` per option; the click is recorded. Add
`data-multiselect` to the container to allow several selections.

**Cards (visual designs).**

```html
<div class="cards">
  <div class="card" data-choice="design1" onclick="toggleSelect(this)">
    <div class="card-image"><!-- mockup content --></div>
    <div class="card-body">
      <h3>Name</h3>
      <p>Description</p>
    </div>
  </div>
</div>
```

**Mockup container, split view, pros and cons.**

```html
<div class="mockup">
  <div class="mockup-header">Preview: Dashboard Layout</div>
  <div class="mockup-body"><!-- your mockup HTML --></div>
</div>

<div class="split">
  <div class="mockup"><!-- left --></div>
  <div class="mockup"><!-- right --></div>
</div>

<div class="pros-cons">
  <div class="pros"><h4>Pros</h4><ul><li>Benefit</li></ul></div>
  <div class="cons"><h4>Cons</h4><ul><li>Drawback</li></ul></div>
</div>
```

**Wireframe building blocks.**

```html
<div class="mock-nav">Logo | Home | About | Contact</div>
<div style="display: flex;">
  <div class="mock-sidebar">Navigation</div>
  <div class="mock-content">Main content area</div>
</div>
<button class="mock-button">Action Button</button>
<input class="mock-input" placeholder="Input field">
<div class="placeholder">Placeholder area</div>
```

**Typography.** `h2` for the page title, `h3` for a heading, `.subtitle` below a title,
`.section` around a block, `.label` for a small uppercase label.

## Side by side

Compose two screens on one page with a fragment of two iframes. Write the two screens first,
then a fragment that frames them:

```html
<h2>Two candidates, side by side</h2>
<div class="frames">
  <iframe src="/screen/layout-a.html"></iframe>
  <iframe src="/screen/layout-b.html"></iframe>
</div>
```

Each iframe keeps its own clicks and choices; both are recorded.

## The event file

Clicks and choices accumulate in `events_file`, one JSON object a line, each naming its screen:

```json
{"ts":"2026-11-26T10:00:01.000Z","screen":"layout.html","type":"click","choice":"a","text":"Option A","id":null}
```

The lines show the exploration path — several choices may be clicked before one settles. An
absent file means no interaction yet; use the terminal reply alone.

## Drawings

An `.excalidraw` file renders as an interactive canvas: the person can drag, add and delete
elements, and every change is saved back into the file after a half-second of quiet, so the
version you read on your next turn is the current one. Drawings suit architecture diagrams,
entity relationships, flow charts — anything the person may want to change spatially.

## Craft

Scale fidelity to the question — wireframes for layout, polish for polish questions. Explain the
question on each page. Two to four options per screen. Iterate as a new file
(`layout-v2.html`), and push a waiting fragment (`<p class="subtitle">Continuing in
terminal…</p>`) when the talk returns to the terminal, so the browser does not hold a settled
choice.
