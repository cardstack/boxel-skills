## Prevent Content Overflow

Use `gap` between flex or grid items and size them to the available space. Avoid fixed dimensions that only work in wide containers.

### Keep short addresses intact

Use `overflow-wrap: break-word` on reusable email and website fields. In a flex row, let the address move to its own line before breaking a long value.

- Set `flex-wrap: wrap` on the row and `max-width: 100%` on both the row and the address item.
- Set `min-width: 0` on the row and its flex or grid ancestors. Keep the address item's default minimum width.

### Keep columns readable

`overflow-wrap: anywhere` lets the browser count breaks within a word when sizing columns. Use it in table cells that can contain long URLs, even in prose.

- In a **grid**, a wide `auto` or `1fr` sibling can squeeze a `minmax(0, 1fr)` track. If both columns can shrink and wrap, try `repeat(2, minmax(0, 1fr))`. Otherwise, stack them with a container query before either becomes unreadable.
- If a **flex item or table cell** shrinks to a few characters, try `min-width: min(6rem, 100%)` on the flex item or `min-width: 6rem` on the table cell. If the columns no longer fit, wrap the row or stack the content.

### Contain scrolling and clipping

For wide code or tables, use a wrapper with `overflow-x: auto` and set `min-width: 0` on enclosing flex or grid items. Check that the card itself doesn't scroll sideways.

Use `boxel-ellipsize` for deliberate single-line truncation. A line clamp limits the number of lines. Text clipped at the right edge still needs wrapping.

### Test values

| Field | Long value | Ordinary value |
| --- | --- | --- |
| URL or website | `https://example.com/` followed by 80 letters without punctuation | `https://example.com/profile` |
| Email | 60 letters followed by `@example.com` | `first.lastname@example.com` |
| Plain text | The same long URL in a sentence | A short sentence |
