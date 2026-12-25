## Prevent Content Overflow

Content must never overflow its container. Design for narrow containers, even on wide screens. Use `gap` between flex or grid items and size them to the available space.

### Keep short addresses intact

Use `overflow-wrap: anywhere` on email, URL and website fields. With `break-word`, a long address overflows when it is nested in flex items that keep their automatic minimum width, as in `EntityDisplayWithIcon`. Because a sibling can squeeze `anywhere` text, give a short address its own line before breaking it mid-word.

- In a **flex row**, set `flex-wrap: wrap` on the row and `max-width: 100%` on both the row and the address item. Set `min-width: 0` on the row and its enclosing flex or grid items. Leave the address item's `flex-basis` at `auto` (`flex: 1 1 auto`, not `flex: 1`), so it moves to its own line before it shrinks.
- In a **grid**, give the address track `minmax(0, 1fr)` so a long address can wrap. For a short label such as "Email" beside an address, use `auto minmax(0, 1fr)`, and stack the label above the address with a container query before a short address breaks. A long label can take the whole row and push the address out of the container, so use the flex row instead.

### Keep columns readable

`overflow-wrap: anywhere` can reduce a long string's min-content width to about one character. A wide sibling can then squeeze a table cell, a flex item or a grid track (`auto`, `1fr` or even `minmax(0, 1fr)`).

- For equal **grid columns** whose contents can wrap, use `repeat(2, minmax(0, 1fr))`, replacing `2` with the column count. To protect one column, set its minimum on the track with `minmax(min(6rem, 100%), 1fr)` or `minmax(min(6rem, 100%), auto)`. Don't set it on the item: `min-width: min(6rem, 100%)` there resolves against the track and shrinks with it.
- On a squeezed **flex item**, replace `min-width: 0` with `min-width: min(6rem, 100%)`.
- In **table cells** that can contain long URLs or email addresses, use `anywhere` even for prose. Set it on any field in the cell that declares its own `overflow-wrap`, since that value overrides the cell's. If the cell gets too narrow, `min-width: 6rem` keeps it readable but can still break a short address. To keep the address whole, use a minimum that fits the [ordinary test address](#test-values) and its icon on one line. If the other columns then get too narrow, give them a minimum too or stack the content. If the table overflows, scroll it or stack the content.
  - With `table-layout: fixed` and a `width` such as `100%` on the table, set each column's minimum as a `width` on its cell in the table's first row (usually its `<th>`). Browsers can ignore `min-width` on cells in a fixed table, and they ignore `width` in later rows. Give every column a `width` in that first row: a column without one can shrink to nothing, and its text spills into the next column or out of the table.

If the minimum widths and gaps no longer fit, wrap the flex row or stack the content with a container query.

### Contain scrolling and clipping

For wide code or tables, use a wrapper with `overflow-x: auto` and set `min-width: 0` on enclosing flex or grid items. Check that the card itself doesn't scroll sideways.

Use `overflow: hidden` only for intentional clipping or `boxel-ellipsize` for single-line truncation. A line clamp limits the number of lines. Text clipped at the right edge still needs wrapping.

### Test values

| Field | Long value | Ordinary value |
| --- | --- | --- |
| URL or website | `https://example.com/` followed by 80 letters without punctuation | `https://example.com/profile` |
| Email | 60 letters followed by `@example.com` | `first.lastname@example.com` |
| Plain text | The same long URL in a sentence | A short sentence |
