from __future__ import annotations

from collections import defaultdict
from typing import Dict, List

from app.schemas.hps import HardwareProjectSpec


def generate_netlist_data(hps: HardwareProjectSpec) -> Dict[str, object]:
    """Generate a structured netlist and KiCad-compatible text netlist from the canonical HPS."""
    nets: Dict[str, List[Dict[str, str]]] = defaultdict(list)
    for conn in hps.connections:
        nets[conn.net_name].append({"ref": conn.from_ref, "pin": conn.from_pin, "role": "source"})
        nets[conn.net_name].append({"ref": conn.to_ref, "pin": conn.to_pin, "role": "target"})

    dedup_nets: List[Dict[str, object]] = []
    for net_name, nodes in nets.items():
        seen = set()
        unique_nodes = []
        for n in nodes:
            key = (n["ref"], n["pin"])
            if key not in seen:
                seen.add(key)
                unique_nodes.append({"ref": n["ref"], "pin": n["pin"]})
        dedup_nets.append({"name": net_name, "nodes": unique_nodes})

    # KiCad S-expression netlist excerpt
    lines = [
        "(export (version \"E\")",
        "  (design",
        f"    (source \"{hps.project.name}\")",
        f"    (comment (number \"1\") (value \"HPS v{hps.schema_version} - rev {hps.project.version_number}\"))",
        "  )",
        "  (components",
    ]
    for c in hps.components:
        sym = c.kicad_symbol or "Custom:Generic"
        lib, part = (sym.split(":", 1) if ":" in sym else ("Custom", sym))
        val = c.value or c.model_number
        lines.append(
            f"    (comp (ref \"{c.ref_des}\") (value \"{val}\") (footprint \"{c.kicad_footprint or ''}\") "
            f"(libsource (lib \"{lib}\") (part \"{part}\")))"
        )
    lines.append("  )")
    lines.append("  (nets")
    for idx, net in enumerate(dedup_nets, start=1):
        lines.append(f"    (net (code \"{idx}\") (name \"{net['name']}\")")
        for n in net["nodes"]:  # type: ignore[union-attr]
            lines.append(f"      (node (ref \"{n['ref']}\") (pin \"{n['pin']}\"))")
        lines.append("    )")
    lines.append("  )")
    lines.append(")")

    return {
        "schema_version": hps.schema_version,
        "board": hps.project.board_name,
        "net_count": len(dedup_nets),
        "component_count": len(hps.components),
        "nets": dedup_nets,
        "kicad_netlist": "\n".join(lines),
    }
