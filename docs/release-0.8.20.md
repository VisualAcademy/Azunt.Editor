# 0.8.20 - Optional code languages and class import

The default editor still offers C#, JavaScript, SQL, HTML and CSS. Enable the
extended set on individual editors at initial render.

```razor
<azunt-editor id="article" name="Html" value="@Model.Html" extended-code-blocks="true" />
```

Blazor uses `ExtendedCodeBlocks="true"`. For standalone server-rendered View
HTML, use `EditorViewerSanitizer.Sanitize(html, extendedCodeBlocks: true)`.

The extended set adds C, C++, Java, Python and Output. Standalone code in
`pre > code` can also carry `language-*` or `lang-*` on either element. The editor
normalizes markup to HTML, cs to C#, js to JavaScript, c++ to cpp and py to Python.
Only recognized languages are stored. For example, `<pre class="language-c">`
becomes `<pre class="az-code-block" data-language="c">`. Source stays encoded.
Preview colors are approximate. Output is plain text.

This option leaves other editors, global templates, image URL policies and
iframe restrictions unchanged. Azunt.Editor.Export ships at the matching
version with its existing export language set. Additional languages export
as ordinary preformatted text.
