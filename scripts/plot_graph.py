#!/usr/bin/env python3
"""
Plot LangGraph workflows and save to assets folder.

Run: uv run python scripts/plot_graph.py

Output:
  - assets/chat_graph.mmd   (Chat agent Mermaid source)
  - assets/chat_graph.png   (Chat agent PNG)
  - assets/escalation_graph.mmd
  - assets/escalation_graph.png
"""

from pathlib import Path

# Project root
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
CONFIG_PATH = str(ROOT / "app" / "config" / "llm.yaml")


def _render_png(inner_graph, mmd_path: Path, png_path: Path) -> bool:
    """Render graph to PNG. Returns True if successful."""
    png_bytes = None
    try:
        png_bytes = inner_graph.draw_mermaid_png()
    except Exception as e:
        print(f"  API render failed: {e}")

    if png_bytes:
        png_path.write_bytes(png_bytes)
        return True

    # Fallback: mmdc (mermaid-cli)
    import subprocess

    try:
        result = subprocess.run(
            ["npx", "-y", "@mermaid-js/mermaid-cli", "-i", str(mmd_path), "-o", str(png_path)],
            capture_output=True,
            text=True,
            timeout=60,
            cwd=str(ROOT),
        )
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired, Exception):
        return False


def _plot_graph(name: str, graph, mmd_name: str, png_name: str) -> None:
    inner = graph.get_graph()
    mmd_path = ASSETS / mmd_name
    png_path = ASSETS / png_name

    mermaid = inner.draw_mermaid()
    mmd_path.write_text(mermaid, encoding="utf-8")
    print(f"  Saved Mermaid: {mmd_path}")

    if _render_png(inner, mmd_path, png_path):
        print(f"  Saved PNG: {png_path}")
    else:
        print(f"  PNG skipped (try: npm install -g @mermaid-js/mermaid-cli)")


def main():
    ASSETS.mkdir(parents=True, exist_ok=True)

    from app.graph import get_chat_graph, get_graph

    print("Plotting chat graph...")
    chat_graph = get_chat_graph(CONFIG_PATH)
    _plot_graph("chat", chat_graph, "chat_graph.mmd", "chat_graph.png")

    print("\nPlotting escalation graph...")
    esc_graph = get_graph(CONFIG_PATH)
    _plot_graph("escalation", esc_graph, "escalation_graph.mmd", "escalation_graph.png")

    print("\nDone. View at https://mermaid.live if PNG failed.")


if __name__ == "__main__":
    main()
