# List

Use for records the user scans and acts on: 我的预约, 设备, 审批记录.

```js
return '<section class="p-card"><h2 class="p-h">我的预约</h2>' +
  (rows.length ? '<div class="p-table-wrap' + (rows.length > 10 ? " p-scroll" : "") + '"><table class="p-table"><thead><tr><th>会议室</th><th>时间</th><th>状态</th><th>操作</th></tr></thead><tbody>' +
    rows.map(function (b) {
      return "<tr><td>" + c.esc(b.room) + (b.floor ? '<span class="p-cell-sub">' + c.esc(b.floor) + "</span>" : "") + "</td><td>" +
        c.esc(b.start + "—" + b.end) + '</td><td><span class="p-tag">' +
        c.esc(b.status) + "</span></td><td>" + actions(b) + "</td></tr>";
    }).join("") + "</tbody></table></div>" +
    (c.data.total || rows.length > 10 ? '<div class="p-table-foot"><span>显示 ' + rows.length + " 条" + (c.data.total ? "，共 " + c.data.total + " 条" : "") + "</span></div>" : "")
   : '<div class="p-empty" data-proposal="FR-L01">暂无预约</div>') + "</section>";
```

- Show an action only when the rule allows it, and still check the rule inside the action: the source usually says the server re-checks.
- Exception: when a scenario exists to show a rejection (for example "已被借出" in the bundled example), keep the action visible in that state so the reviewer can trigger the rejection. Say so in `trace.md`.
- Always define the empty list state (`.p-empty`), permission/role filtering or disabled reasons, and load/action failure feedback (`SEM-1`); escape all dynamic cell values with `c.esc(...)` (`SEC-3`) and never use `javascript:` links or inline `on*=` attributes (`SEC-4`).
- For worst-case content ([worst-case content](../references/worst-case-content.md)): wrap tables in `.p-table-wrap` (add `.p-scroll` when lists reach 20–40 rows), show `.p-table-foot` for row/total counts, and render missing optional sub-fields as `"—"` instead of `"null"` when a column displays empty values.
