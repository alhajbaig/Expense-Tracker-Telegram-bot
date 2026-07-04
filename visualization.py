import matplotlib
matplotlib.use("Agg")  # Non-interactive backend

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
from io import BytesIO

from database import get_category_summary, get_daily_spending
from config import CURRENCY_SYMBOL


# --------------------------------------------------------
# COLOR PALETTE (modern dark theme, neon accents)
# --------------------------------------------------------

DARK_BG = "#1a1a2e"
CARD_BG = "#16213e"
TEXT_COLOR = "#e0e0e0"
GRID_COLOR = "#2a2a4a"

NEON_COLORS = [
    "#00d2ff",  # Cyan
    "#ff6b6b",  # Coral
    "#ffd93d",  # Gold
    "#6bcb77",  # Green
    "#a855f7",  # Purple
    "#ff922b",  # Orange
    "#f472b6",  # Pink
    "#38bdf8",  # Sky Blue
    "#34d399",  # Emerald
    "#fb923c",  # Amber
    "#c084fc",  # Violet
    "#e879f9",  # Fuchsia
]


# --------------------------------------------------------
# PIE CHART — Category Spending
# --------------------------------------------------------

def generate_pie_chart(user_id):
    """Generate a dark-themed pie chart of category-wise spending."""

    categories = get_category_summary(user_id, "expense")

    if not categories:
        return None

    labels = [cat for cat, _ in categories]
    amounts = [amt for _, amt in categories]

    # Create figure
    fig, ax = plt.subplots(figsize=(8, 6))
    fig.patch.set_facecolor(DARK_BG)
    ax.set_facecolor(DARK_BG)

    colors = NEON_COLORS[:len(labels)]

    wedges, texts, autotexts = ax.pie(
        amounts,
        labels=None,
        autopct="%1.1f%%",
        colors=colors,
        startangle=140,
        pctdistance=0.82,
        wedgeprops=dict(
            width=0.45,
            edgecolor=DARK_BG,
            linewidth=2
        ),
    )

    # Style percentage text
    for autotext in autotexts:
        autotext.set_color(TEXT_COLOR)
        autotext.set_fontsize(10)
        autotext.set_fontweight("bold")

    # Legend
    legend_labels = [
        f"{label}  —  {CURRENCY_SYMBOL}{amt:,.0f}"
        for label, amt in zip(labels, amounts)
    ]

    legend = ax.legend(
        wedges,
        legend_labels,
        loc="center left",
        bbox_to_anchor=(1.0, 0.5),
        fontsize=10,
        frameon=False,
        labelcolor=TEXT_COLOR,
    )

    total = sum(amounts)
    ax.set_title(
        f"📊 Monthly Spending Breakdown\nTotal: {CURRENCY_SYMBOL}{total:,.0f}",
        color=TEXT_COLOR,
        fontsize=14,
        fontweight="bold",
        pad=20,
    )

    plt.tight_layout()

    # Save to buffer
    buf = BytesIO()
    fig.savefig(
        buf,
        format="png",
        dpi=150,
        bbox_inches="tight",
        facecolor=DARK_BG,
    )
    buf.seek(0)
    plt.close(fig)

    return buf


# --------------------------------------------------------
# BAR CHART — Daily Spending
# --------------------------------------------------------

def generate_bar_chart(user_id):
    """Generate a dark-themed bar chart of daily spending this month."""

    daily = get_daily_spending(user_id)

    if not daily:
        return None

    days = [int(d) for d, _ in daily]
    amounts = [a for _, a in daily]

    fig, ax = plt.subplots(figsize=(10, 5))
    fig.patch.set_facecolor(DARK_BG)
    ax.set_facecolor(DARK_BG)

    # Gradient bars
    bars = ax.bar(
        days,
        amounts,
        color="#00d2ff",
        edgecolor="#00d2ff",
        alpha=0.85,
        width=0.7,
        zorder=3,
    )

    # Highlight the max bar
    max_idx = amounts.index(max(amounts))
    bars[max_idx].set_color("#ff6b6b")
    bars[max_idx].set_edgecolor("#ff6b6b")

    # Styling
    ax.set_xlabel("Day of Month", color=TEXT_COLOR, fontsize=11)
    ax.set_ylabel(f"Amount ({CURRENCY_SYMBOL})", color=TEXT_COLOR, fontsize=11)
    ax.set_title(
        "📈 Daily Spending This Month",
        color=TEXT_COLOR,
        fontsize=14,
        fontweight="bold",
        pad=15,
    )

    ax.tick_params(colors=TEXT_COLOR, which="both")
    ax.spines["bottom"].set_color(GRID_COLOR)
    ax.spines["left"].set_color(GRID_COLOR)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax.yaxis.set_major_formatter(
        ticker.FuncFormatter(lambda x, _: f"{CURRENCY_SYMBOL}{x:,.0f}")
    )

    ax.grid(axis="y", color=GRID_COLOR, alpha=0.3, linestyle="--", zorder=0)

    plt.tight_layout()

    buf = BytesIO()
    fig.savefig(
        buf,
        format="png",
        dpi=150,
        bbox_inches="tight",
        facecolor=DARK_BG,
    )
    buf.seek(0)
    plt.close(fig)

    return buf
