// ABOUTME: Repairs Gemini Image Edit's background and thinking combos when a workflow loads.
// ABOUTME: A workflow saved before they existed restores the image grid's DOM slot into background.

import { app } from "../../../scripts/app.js";

// background and thinking follow grid_images on this node, and LiteGraph
// restores widgets_values by position. A workflow saved before they existed
// therefore puts the image grid's DOM widget slot ("") into background and
// leaves thinking at its default. ComfyUI refuses to queue a combo value
// outside its options, so reset only a value the options do not hold.
const REPAIRED_COMBOS = ["background", "thinking"];

export function repairImageOptions(node) {
    for (const name of REPAIRED_COMBOS) {
        const widget = node.widgets?.find((w) => w.name === name);
        if (widget && !widget.options?.values?.includes(widget.value)) {
            widget.value = "default";
        }
    }
}

app.registerExtension({
    name: "erpk.gemini.image_edit_repair",

    async beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData.name !== "GeminiImageEdit") return;

        const onConfigure = nodeType.prototype.onConfigure;
        nodeType.prototype.onConfigure = function () {
            const r = onConfigure?.apply(this, arguments);
            repairImageOptions(this);
            return r;
        };
    },
});
