import test from 'node:test'
import assert from 'node:assert/strict'
import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { createServer } from 'vite'

test('le texte analysé est affiché sans interpréter de HTML', async () => {
  const server = await createServer({ server: { middlewareMode: true }, appType: 'custom', logLevel: 'silent' })
  try {
    const { default: EntityHighlighter } = await server.ssrLoadModule('/src/components/EntityHighlighter.jsx')
    const text = '<img src=x onerror=alert(1)> médicament'
    const html = renderToStaticMarkup(React.createElement(EntityHighlighter, { text, entities: { by_type: { drug_name: { values: ['médicament'] } } } }))
    assert.match(html, /&lt;img/)
    assert.doesNotMatch(html, /<img/)
    assert.match(html, /entity-highlight/)
  } finally { await server.close() }
})
