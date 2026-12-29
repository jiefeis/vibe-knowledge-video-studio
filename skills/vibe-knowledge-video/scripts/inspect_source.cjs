// Read TypeScript syntax with the studio's pinned compiler. Never import episode code.
const fs = require('node:fs');
const path = require('node:path');
const {studio, root, files, readTimeline} = JSON.parse(fs.readFileSync(0, 'utf8'));
const ts = require(path.join(studio, 'node_modules', 'typescript'));
const errors = [];
const reviews = [];
const strings = {};
const timeline = {};
const names = new Set(['CAPTIONS', 'TRANSITION_WINDOWS', 'T3_CONCEPTS']);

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
    if (ts.isStringLiteralLike(node) || ts.isTemplateLiteralToken(node) || ts.isJsxText(node)) {
      words.push(node.text);
      if (/@keyframes\b|\btransition\s*:/.test(node.text)) errors.push(at(node) + ' CSS animation/transition');
    }
    if (ts.isPropertyAssignment(node) && node.name.text === 'transition') {
      const css = ts.isStringLiteralLike(node.initializer) || ts.isTemplateExpression(node.initializer);
      (css ? errors : reviews).push(at(node) + ' check transition property for CSS animation');
    }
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
    if (readTimeline && file === 'timeline.ts' && ts.isVariableDeclaration(node)
        && ts.isVariableStatement(node.parent.parent) && node.parent.parent.parent === src
        && names.has(node.name.text) && node.initializer) {
      const key = node.name.text;
      try {
        timeline[key] = literal(node.initializer);
      } catch {
        errors.push(at(node) + ' ' + key + ' is computed or incomplete. Provide --timeline-json');
      }
    }
    ts.forEachChild(node, visit);
  }
  visit(src);
  strings[file] = words.join('\n');
}
process.stdout.write(JSON.stringify({errors, reviews, strings, timeline}));
