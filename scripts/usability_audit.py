"""Static usability audit for NFR-03.

There is no access to real users or a browser automation runtime, so usability is
measured through three reproducible proxies:

  1. legibility      - distribution of font sizes declared in the template
  2. affordance      - how many interactive controls expose a readable label
  3. interaction cost- number of actions needed for the two critical tasks

Usage: python scripts/usability_audit.py
"""

import collections
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(ROOT, "templates", "index.html")

TAILWIND_PX = {
    "text-xs": 12,
    "text-sm": 14,
    "text-base": 16,
    "text-lg": 18,
    "text-xl": 20,
    "text-2xl": 24,
}


def font_sizes(html):
    """Count explicit pixel sizes plus the standard Tailwind text-* classes."""
    counts = collections.Counter()
    for value in re.findall(r"text-\[(\d+)px\]", html):
        counts[int(value)] += 1
    for name, px in TAILWIND_PX.items():
        counts[px] += len(re.findall(rf"\b{name}\b", html))
    return counts


def interactive_controls(html):
    buttons = re.findall(r"<button\b[^>]*>", html)
    inputs = re.findall(r"<input\b[^>]*>", html)
    labelled_buttons = [b for b in buttons if "aria-label" in b]
    labelled_inputs = [i for i in inputs if "aria-label" in i or "id=" in i]
    return len(buttons), len(labelled_buttons), len(inputs), len(labelled_inputs)


def main():
    html = open(TEMPLATE, encoding="utf-8").read()

    sizes = font_sizes(html)
    total_text = sum(sizes.values())
    small = sum(count for px, count in sizes.items() if px < 14)

    buttons, buttons_labelled, inputs, inputs_labelled = interactive_controls(html)

    print("NFR-03 usability audit (static, templates/index.html)")
    print("=" * 62)
    print(f"text nodes measured            : {total_text}")
    for px in sorted(sizes):
        print(f"  font size {px:>2}px            : {sizes[px]}")
    print(f"text below 14px                : {small} ({small / max(total_text, 1):.0%})")
    print()
    print(f"<button> elements              : {buttons}")
    print(f"  with aria-label              : {buttons_labelled}")
    print(f"<input> elements               : {inputs}")
    print(f"  with aria-label or id        : {inputs_labelled}")
    print()
    print("Interaction cost (counted from the template and route handlers):")
    print("  driver advance a shipment    : 1 login (2 fields + submit) + 1 'Update Status' = 4 actions")
    print("  customer track a parcel      : 1 field + 1 'Track Parcel' = 2 actions")
    print()
    print("Known limitation: no user testing and no browser automation were performed;")
    print("these figures are static proxies, not measured task times.")


if __name__ == "__main__":
    main()
