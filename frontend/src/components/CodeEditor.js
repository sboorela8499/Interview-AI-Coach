"use client";

import { acceptCompletion, completeAnyWord } from "@codemirror/autocomplete";
import { indentWithTab } from "@codemirror/commands";
import { java } from "@codemirror/lang-java";
import { javascript } from "@codemirror/lang-javascript";
import { python } from "@codemirror/lang-python";
import { indentUnit } from "@codemirror/language";
import { EditorState } from "@codemirror/state";
import { oneDark } from "@codemirror/theme-one-dark";
import { EditorView, keymap } from "@codemirror/view";
import { basicSetup } from "codemirror";
import { useEffect, useRef } from "react";

const words = (s) => s.split(" ");

const LANGUAGES = {
  python: {
    support: python,
    indent: "    ",
    // Keywords and builtins already come from the Python language package.
    builtins: words("collections Counter defaultdict deque heapq heappush heappop bisect"),
    members: words("append extend insert pop remove sort reverse index count keys values items get setdefault add discard union intersection join split strip lower upper replace find startswith endswith isalnum isalpha isdigit popleft appendleft"),
  },
  javascript: {
    support: javascript,
    indent: "  ",
    builtins: words("Array Map Set Math Object String Number Boolean JSON Infinity console return new true false null undefined"),
    members: words("length push pop shift unshift slice splice sort reverse map filter reduce forEach includes indexOf join split charAt charCodeAt toLowerCase toUpperCase replace trim get set has delete add keys values entries max min floor ceil abs log"),
  },
  java: {
    // The Java package has no completion of its own, so also suggest words already in the file.
    anyWord: true,
    support: java,
    indent: "    ",
    builtins: words("String Integer Character Math Arrays Collections List ArrayList Map HashMap Set HashSet Deque ArrayDeque Queue LinkedList PriorityQueue Stack StringBuilder int long double boolean char void new return while for if else class public private static final true false null"),
    members: words("length size add get set put remove contains containsKey getOrDefault isEmpty charAt substring toCharArray indexOf equals sort asList fill push pop peek offer poll append reverse toString keySet values entrySet getKey getValue max min abs"),
  },
};

/** Suggests methods after a ".", otherwise keywords and common library names. */
function librarySource({ builtins, members }) {
  return (context) => {
    const word = context.matchBefore(/\w*/);
    const afterDot = context.state.sliceDoc(Math.max(0, word.from - 1), word.from) === ".";
    if (word.from === word.to && !afterDot && !context.explicit) return null;
    const list = afterDot ? members : builtins;
    return { from: word.from, options: list.map((label) => ({ label, type: afterDot ? "method" : "keyword" })), validFor: /^\w*$/ };
  };
}

const sizing = EditorView.theme({
  "&": { height: "420px", fontSize: "14px" },
  ".cm-scroller": { fontFamily: '"JetBrains Mono", monospace' },
});

/** Remounts when `docKey` changes, so each question and language gets its own editor. */
export default function CodeEditor({ docKey, language, initialValue, onChange, onSubmit, readOnly }) {
  const host = useRef(null);
  const view = useRef(null);
  const handlers = useRef({ onChange, onSubmit });
  handlers.current = { onChange, onSubmit };

  useEffect(() => {
    const lang = LANGUAGES[language];
    const support = lang.support();
    view.current = new EditorView({
      parent: host.current,
      state: EditorState.create({
        doc: initialValue,
        extensions: [
          keymap.of([{ key: "Mod-Enter", run: () => (handlers.current.onSubmit(), true) }]),
          basicSetup,
          keymap.of([{ key: "Tab", run: acceptCompletion }, indentWithTab]),
          support,
          support.language.data.of({ autocomplete: librarySource(lang) }),
          ...(lang.anyWord ? [support.language.data.of({ autocomplete: completeAnyWord })] : []),
          indentUnit.of(lang.indent),
          oneDark,
          sizing,
          EditorView.contentAttributes.of({ "aria-label": "Code editor" }),
          EditorView.editable.of(!readOnly),
          EditorView.updateListener.of((u) => u.docChanged && handlers.current.onChange(u.state.doc.toString())),
        ],
      }),
    });
    return () => view.current.destroy();
    // initialValue is only read when the editor is (re)created.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [docKey, language, readOnly]);

  return <div ref={host} className="overflow-hidden rounded-md border border-line" />;
}
