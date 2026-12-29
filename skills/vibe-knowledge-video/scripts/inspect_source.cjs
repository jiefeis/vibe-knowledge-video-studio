// Read TypeScript syntax with the studio's pinned compiler. Never import episode code.
const fs = require('node:fs');
const path = require('node:path');
const {studio, root, files, readTimeline} = JSON.parse(fs.readFileSync(0, 'utf8'));
const ts = require(path.join(studio, 'node_modules', 'typescript'));
const errors = [];
const reviews = [];
const strings = {};
const timeline = {};
const declared = new Set();
const motion = new Set(['animation', 'animationName', 'transition', 'transitionProperty']);
const disabled = /^(?:none|initial|unset|revert)?\s*(?:!\s*important)?$/i;
const names = new Set(['CAPTIONS', 'TRANSITION_WINDOWS', 'T3_CONCEPTS']);

// A tutorial may DISPLAY CSS as text. Only block motion instructions we
// can tie to a style context. Contexts resolved at runtime need inspection.
function inspectCSS(node, src, at, isText) {
  if (isText) {
    const declarations = /\b(?:animation(?:-name)?|transition(?:-property)?)\s*:([^;}]*)/gi;
    if (!/@keyframes\b/i.test(node.text) &&
        ![...node.text.matchAll(declarations)].some(([, value]) => !disabled.test(value.trim()))) return;
    const element = ts.findAncestor(node, ts.isJsxElement);
    const tag = element?.openingElement.tagName.getText(src);
    if (tag === 'pre' || tag === 'code') return;
    (tag === 'style' ? errors : reviews).push(at(node) + ' CSS animation/transition in text');
    return;
  }
  if (!ts.isPropertyAssignment(node) || !motion.has(node.name.text)) return;
  const value = node.initializer;
  if (ts.isStringLiteralLike(value) && disabled.test(value.text.trim())) return;
  const expression = node.parent.parent;
  const inline = ts.isJsxExpression(expression) && ts.isJsxAttribute(expression.parent)
    && expression.parent.name.text === 'style';
  const explicit = ts.isStringLiteralLike(value) || ts.isTemplateExpression(value);
  (inline && explicit ? errors : reviews).push(at(node) + ' check CSS ' + node.name.text);
}

// Accept only data. Executing timeline.ts would run arbitrary imports and depend
// on the render environment. Computed timelines can supply a resolved JSON export.
function literal(node) {
  if (ts.isAsExpression(node) || ts.isSatisfiesExpression(node) || ts.isParenthesizedExpression(node)) {
    return literal(node.expression);
  }
  if (ts.isStringLiteralLike(node)) return node.text;
  if (ts.isNumericLiteral(node)) return Number(node.text);
  if (node.kind === ts.SyntaxKind.TrueKeyword) return true;
  if (node.kind === ts.SyntaxKind.FalseKeyword) return false;
  if (node.kind === ts.SyntaxKind.NullKeyword) return null;
  if (ts.isArrayLiteralExpression(node)) return node.elements.map(literal);
  if (ts.isObjectLiteralExpression(node)) {
    const data = Object.create(null);
    for (const prop of node.properties) {
      if (!ts.isPropertyAssignment(prop) || prop.name.text === undefined) break;
      data[prop.name.text] = literal(prop.initializer);
    }
    if (Object.keys(data).length === node.properties.length) return data;
  }
  throw new Error('expected literal data');
}

for (const file of files) {
  const src = ts.createSourceFile(file, fs.readFileSync(path.join(root, file), 'utf8'),
    ts.ScriptTarget.Latest, true);
  const words = [];
  const at = node => file + ':' + (src.getLineAndCharacterOfPosition(node.getStart(src)).line + 1);
  for (const issue of src.parseDiagnostics) {
    errors.push(file + ': ' + ts.flattenDiagnosticMessageText(issue.messageText, ' '));
  }
  function visit(node) {
    const isText = ts.isStringLiteralLike(node) || ts.isTemplateLiteralToken(node) || ts.isJsxText(node);
    if (isText) words.push(node.text);
    inspectCSS(node, src, at, isText);
    if (ts.isCallExpression(node)) {
      const name = node.expression.getText(src).replace(/\s/g, '');
      if (name === 'Math.random' || /(^|\.)setTimeout$/.test(name)) errors.push(at(node) + ' ' + name + '()');
      const options = node.arguments[3];
      if (name === 'interpolate' && (!options || (ts.isObjectLiteralExpression(options)
          && !options.properties.some(p => p.name?.text === 'easing')))) {
        reviews.push(at(node) + ' linear interpolation: verify that uniform speed is intentional');
      }
    }
    if (ts.isPropertyAccessExpression(node) && node.name.text === 'sine' && node.expression.getText(src) === 'Easing') {
      errors.push(at(node) + ' invalid Easing.sine (use Easing.sin)');
    }
    if (ts.isJsxSelfClosingElement(node) || ts.isJsxOpeningElement(node)) {
      const attrs = new Set(node.attributes.properties.map(p => p.name?.text));
      if (attrs.has('pathLength') && attrs.has('strokeDashoffset') && !attrs.has('strokeDasharray')) {
        errors.push(at(node) + ' pathLength and strokeDashoffset without strokeDasharray');
      }
    }
    if (file === 'timeline.ts' && ts.isVariableDeclaration(node)
        && ts.isVariableStatement(node.parent.parent) && node.parent.parent.parent === src
        && names.has(node.name.text)) {
      const key = node.name.text;
      declared.add(key);
      if (readTimeline) {
        try {
          timeline[key] = literal(node.initializer);
        } catch {
          errors.push(at(node) + ' ' + key + ' is computed or incomplete. Provide --timeline-json');
        }
      }
    }
    ts.forEachChild(node, visit);
  }
  visit(src);
  strings[file] = words.join('\n');
}
process.stdout.write(JSON.stringify({errors, reviews, strings, timeline, declared: [...declared]}));
