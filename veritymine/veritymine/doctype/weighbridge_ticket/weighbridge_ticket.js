frappe.ui.form.on("Weighbridge Ticket", {
    refresh(frm) {
        veritymine.setup_mine_filters(frm, {
            mine: "mine",
            working_area: "source_working_area",
            stockpile: "destination_stockpile",
        });
    },
    gross_weight(frm) {
        frm.trigger("recalculate_weights");
    },
    tare_weight(frm) {
        frm.trigger("recalculate_weights");
    },
    moisture_pct(frm) {
        frm.trigger("recalculate_weights");
    },
    recalculate_weights(frm) {
        const net = flt(frm.doc.gross_weight) - flt(frm.doc.tare_weight);
        const dry = net * (1 - flt(frm.doc.moisture_pct) / 100);
        frm.set_value("net_weight", net);
        frm.set_value("dry_weight", dry);
    },
});
