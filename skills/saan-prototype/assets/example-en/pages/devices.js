Proto.page("devices", {
  label: "Devices",
  render: function (c) {
    var rows = c.data.devices.map(function (d) {
      var act = c.rules.canBorrow(d)
        ? '<button class="p-btn primary" data-action="borrow" data-id="' + c.esc(d.id) + '" data-rule="FR-B01">Borrow</button>'
        : c.rules.canReturn(d, c.role.id)
          ? '<button class="p-btn" data-action="return" data-id="' + c.esc(d.id) + '" data-rule="FR-R01">Return</button>'
          : '<button class="p-btn" data-action="borrow" data-id="' + c.esc(d.id) + '" data-rule="FR-B02">Borrow</button>';
      var sub = Object.prototype.hasOwnProperty.call(d, "meta")
        ? '<span class="p-cell-sub">' + (d.meta ? c.esc(d.meta) : "—") + "</span>"
        : "";
      return "<tr><td>" + c.esc(d.name) + sub + '</td><td><span class="p-tag">' + c.esc(d.status) + "</span></td><td>" + act + "</td></tr>";
    }).join("");
    var wrapClass = "p-table-wrap" + (c.data.devices.length > 10 ? " p-scroll" : "");
    var foot = c.data.total || c.data.devices.length > 1
      ? '<div class="p-table-foot"><span>Showing ' + c.data.devices.length + (c.data.total ? " of " + c.data.total : "") + "</span></div>"
      : "";
    return '<section class="p-card"><h2 class="p-h">Devices</h2>' +
      '<div class="' + wrapClass + '"><table class="p-table"><thead><tr><th>Name</th><th>Status</th><th>Action</th></tr></thead><tbody>' + rows + "</tbody></table></div>" +
      foot +
      '<p class="p-pending p-review-only" data-open="Q-01">Borrowing period is undecided; the form does not collect a due date yet</p></section>';
  }
});
Proto.action("borrow", function (c, a) {
  var d = c.data.devices.filter(function (x) { return x.id === a.id; })[0];
  if (!c.rules.canBorrow(d)) return c.flash("This device is already borrowed", { kind: "error", proposal: "FR-B02" });
  d.status = "Borrowed"; d.holder = c.role.id;
  c.flash("Borrowed successfully", { proposal: "FR-B01" });
});
Proto.action("return", function (c, a) {
  var d = c.data.devices.filter(function (x) { return x.id === a.id; })[0];
  if (!c.rules.canReturn(d, c.role.id)) return c.flash("Only the current holder can return this device", { kind: "error", proposal: "FR-R01" });
  d.status = "Available"; d.holder = null;
  c.flash("Returned", { proposal: "FR-R01" });
});
