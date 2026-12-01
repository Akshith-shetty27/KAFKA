<script setup>
/**
 * Code editor (CodeMirror 6). Colours come from the theme's CSS tokens, so it
 * matches all five themes without per-theme code. v-model is the code;
 * `language` switches highlighting in place (no remount, undo history kept).
 * Ctrl/⌘+Enter emits `run`, Ctrl/⌘+Shift+Enter emits `submit`.
 */
import { indentWithTab } from '@codemirror/commands'
import { javascript } from '@codemirror/lang-javascript'
import { python } from '@codemirror/lang-python'
import { SQLite, sql } from '@codemirror/lang-sql'
import { HighlightStyle, indentUnit, syntaxHighlighting } from '@codemirror/language'
import { Compartment, EditorState } from '@codemirror/state'
import { EditorView, keymap } from '@codemirror/view'
import { tags as t } from '@lezer/highlight'
import { basicSetup } from 'codemirror'
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'

const props = defineProps({
  language: { type: String, default: 'python' },
  label: { type: String, default: 'Code editor' },
})
const code = defineModel({ type: String, default: '' })
const emit = defineEmits(['run', 'submit'])

const host = ref(null)
let view = null
const languageSlot = new Compartment()

const LANG = {
  python: () => [python(), indentUnit.of('    ')],
  javascript: () => [javascript(), indentUnit.of('  ')],
  // SQL is often written as one long line: wrap it rather than scroll it under the line numbers.
  sql: () => [sql({ dialect: SQLite, upperCaseKeywords: true }), indentUnit.of('  '), EditorView.lineWrapping],
}

const highlight = HighlightStyle.define([
  { tag: [t.keyword, t.controlKeyword, t.definitionKeyword, t.moduleKeyword, t.operatorKeyword], color: 'var(--k-accent-text)' },
  { tag: [t.string, t.special(t.string), t.regexp], color: 'var(--k-warning)' },
  { tag: [t.number, t.bool, t.null, t.atom], color: 'var(--k-signal)' },
  { tag: [t.comment, t.lineComment, t.blockComment], color: 'var(--k-text-muted)', fontStyle: 'italic' },
  { tag: [t.function(t.definition(t.variableName)), t.definition(t.className), t.className], color: 'var(--k-text)', fontWeight: '600' },
  { tag: [t.self, t.special(t.variableName)], color: 'var(--k-accent-text)', fontStyle: 'italic' },
  { tag: [t.operator, t.punctuation, t.bracket], color: 'var(--k-text-muted)' },
])

const theme = EditorView.theme({
  '&': { height: '100%', backgroundColor: 'transparent', color: 'var(--k-text)', fontSize: '13.5px' },
  '&.cm-focused': { outline: 'none' },
  '.cm-scroller': { fontFamily: 'var(--font-mono)', lineHeight: '1.65' },
  '.cm-content': { caretColor: 'var(--k-accent)', padding: '12px 0' },
  '.cm-cursor, .cm-dropCursor': { borderLeftColor: 'var(--k-accent)', borderLeftWidth: '2px' },
  '.cm-gutters': { backgroundColor: 'transparent', color: 'var(--k-text-muted)', border: 'none', paddingLeft: '6px' },
  '.cm-activeLine': { backgroundColor: 'color-mix(in srgb, var(--k-text) 4%, transparent)' },
  '.cm-activeLineGutter': { backgroundColor: 'transparent', color: 'var(--k-text)' },
  '&.cm-focused .cm-selectionBackground, .cm-selectionBackground, ::selection': {
    backgroundColor: 'color-mix(in srgb, var(--k-accent) 28%, transparent) !important',
  },
  '.cm-matchingBracket': { backgroundColor: 'color-mix(in srgb, var(--k-accent) 25%, transparent)', outline: 'none' },
  '.cm-foldPlaceholder': { backgroundColor: 'transparent', border: '1px solid var(--k-rule-soft)', color: 'var(--k-text-muted)' },
  '.cm-tooltip': { backgroundColor: 'var(--k-raised)', border: '1px solid var(--k-rule-soft)', color: 'var(--k-text)' },
  '.cm-tooltip-autocomplete > ul > li[aria-selected]': { backgroundColor: 'var(--k-accent)', color: 'var(--k-on-accent)' },
  '.cm-panels': { backgroundColor: 'var(--k-raised)', color: 'var(--k-text)' },
  '.cm-searchMatch': { backgroundColor: 'color-mix(in srgb, var(--k-warning) 30%, transparent)' },
})

onMounted(() => {
  view = new EditorView({
    parent: host.value,
    state: EditorState.create({
      doc: code.value,
      extensions: [
        basicSetup,
        keymap.of([
          { key: 'Mod-Enter', run: () => (emit('run'), true) },
          { key: 'Mod-Shift-Enter', run: () => (emit('submit'), true) },
          indentWithTab,
        ]),
        languageSlot.of(LANG[props.language]?.() ?? []),
        syntaxHighlighting(highlight),
        theme,
        EditorView.contentAttributes.of({ 'aria-label': props.label }),
        EditorView.updateListener.of((update) => {
          if (update.docChanged) code.value = update.state.doc.toString()
        }),
      ],
    }),
  })
})

// Outside changes (language switch loads that language's draft, Reset): replace the document.
watch(code, (value) => {
  if (view && value !== view.state.doc.toString()) {
    view.dispatch({ changes: { from: 0, to: view.state.doc.length, insert: value } })
  }
})
watch(
  () => props.language,
  (lang) => view?.dispatch({ effects: languageSlot.reconfigure(LANG[lang]?.() ?? []) }),
)

onBeforeUnmount(() => view?.destroy())

defineExpose({ focus: () => view?.focus() })
</script>

<template>
  <div ref="host" class="h-full min-h-0" />
</template>
