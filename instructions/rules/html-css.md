---
description: HTML and CSS conventions
globs: ["**/*.html", "**/*.css"]
---
<!-- Condensed from the Google HTML/CSS Style Guide (CC BY 3.0): https://google.github.io/styleguide/htmlcssguide.html -->
# HTML and CSS

Match the surrounding code's conventions and the project's formatter and linter configuration; they override this file.

## HTML
- Start documents with `<!doctype html>`, declare `<meta charset="utf-8">`, and use valid HTML.
- Use elements for their purpose: headings for headings, `<a href>` for links (not a clickable `<div>`).
- Give every image meaningful `alt` text; use `alt=""` when the image is decorative or the text would be redundant. Provide captions or transcripts for audio and video where available.
- In plain HTML/CSS files, keep structure, presentation, and behavior separate: no inline `style`, no presentational elements (`<center>`, `<u>`), no inline event handlers. Follow the framework's conventions in component or template files.
- Omit `type` on `<link rel="stylesheet">` and `<script>` when they are CSS or JavaScript. Keep it for `module` and for non-JavaScript blocks (`importmap`, `application/json`, `application/ld+json`).
- Avoid unnecessary `id` attributes; style with classes and script with `data-` attributes.

## CSS
- Use valid CSS; modern features and necessary vendor prefixes are fine.
- Class names: lowercase, hyphen-separated, descriptive of purpose, not presentational or cryptic (`.gallery`, not `.button-green` or `.yee-1901`). Follow the project's existing convention (for example BEM) if there is one.
- Do not qualify classes with element names (`.error`, not `div.error`). Avoid ID selectors.
- Use shorthand when you set all of its components in new code; do not rewrite existing longhand declarations, because shorthand resets omitted sub-properties.
- Omit units after `0` lengths (`margin: 0`); keep them where required (`0s`, `flex-basis`, `calc()`). Keep the leading `0` (`0.8em`).
- Avoid `!important` (utility classes excepted); use selector specificity instead. Avoid user-agent detection and CSS hacks; try a different approach first.
