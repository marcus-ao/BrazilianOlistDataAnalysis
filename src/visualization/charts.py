"""Visualization chart utilities for AARRR and RFM analysis."""

from __future__ import annotations

from pathlib import Path
from typing import Dict

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def _require_columns(df: pd.DataFrame, required: list[str], method_name: str) -> None:
    """Raise a clear error when required columns are missing."""
    missing = [column for column in required if column not in df.columns]
    if missing:
        joined = ", ".join(missing)
        raise ValueError(f"{method_name} is missing required columns: {joined}")


def _to_datetime_safe(series: pd.Series) -> pd.Series:
    """Convert to datetime when possible; otherwise keep original values."""
    try:
        return pd.to_datetime(series)
    except (ValueError, TypeError):
        return series


class AARRRCharts:
    """Chart helper for AARRR funnel analysis."""

    def __init__(self, output_dir: str = "reports/figures") -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.colors = {
            "acquisition": "#1f77b4",
            "activation": "#2ca02c",
            "retention": "#ff7f0e",
            "revenue": "#d62728",
            "referral": "#9467bd",
        }

    def _save(self, fig: go.Figure, filename: str, save: bool) -> None:
        if save:
            fig.write_html(self.output_dir / filename)

    # Standard AARRR stage order for funnel display.
    _STAGE_ORDER = ["Acquisition", "Activation", "Retention", "Revenue", "Referral"]
    _STAGE_COLOR_KEY = {
        "acquisition": "acquisition",
        "activation": "activation",
        "retention": "retention",
        "revenue": "revenue",
        "referral": "referral",
    }

    def plot_funnel(self, funnel_data: pd.DataFrame, save: bool = True) -> go.Figure:
        _require_columns(
            funnel_data,
            ["stage", "user_count", "conversion_rate"],
            "plot_funnel",
        )

        # Preserve AARRR business order instead of sorting by user_count.
        if "stage_order" in funnel_data.columns:
            ordered = funnel_data.sort_values("stage_order").copy()
        else:
            stage_rank = {s: i for i, s in enumerate(self._STAGE_ORDER)}
            ordered = funnel_data.copy()
            ordered["_rank"] = ordered["stage"].map(stage_rank)
            if ordered["_rank"].isna().any():
                ordered["_rank"] = ordered["_rank"].fillna(len(stage_rank))
            ordered = ordered.sort_values("_rank").drop(columns="_rank")

        # Map colours by stage name so they stay correct regardless of order.
        colors = [
            self.colors.get(self._STAGE_COLOR_KEY.get(s.lower(), ""), "#636efa")
            for s in ordered["stage"]
        ]

        fig = go.Figure(
            go.Funnel(
                y=ordered["stage"],
                x=ordered["user_count"],
                text=[
                    f"{users:,.0f}<br>{conv:.2f}%"
                    for users, conv in zip(
                        ordered["user_count"],
                        ordered["conversion_rate"],
                    )
                ],
                textposition="inside",
                marker=dict(color=colors),
            )
        )

        fig.update_layout(
            title="AARRR Funnel Overview",
            height=550,
            showlegend=False,
            paper_bgcolor="white",
            plot_bgcolor="white",
        )

        self._save(fig, "aarrr_funnel.html", save)
        return fig

    def plot_acquisition_trend(
        self,
        monthly_data: pd.DataFrame,
        save: bool = True,
    ) -> go.Figure:
        _require_columns(
            monthly_data,
            ["month", "new_customers", "cumulative_customers"],
            "plot_acquisition_trend",
        )
        x = _to_datetime_safe(monthly_data["month"])

        fig = make_subplots(
            rows=1,
            cols=2,
            subplot_titles=("New Customers", "Cumulative Customers"),
        )

        fig.add_trace(
            go.Bar(
                x=x,
                y=monthly_data["new_customers"],
                name="New Customers",
                marker_color=self.colors["acquisition"],
            ),
            row=1,
            col=1,
        )

        fig.add_trace(
            go.Scatter(
                x=x,
                y=monthly_data["cumulative_customers"],
                name="Cumulative Customers",
                mode="lines+markers",
                line=dict(color=self.colors["acquisition"], width=3),
            ),
            row=1,
            col=2,
        )

        fig.update_layout(
            title="Acquisition Trend",
            height=500,
            showlegend=False,
            paper_bgcolor="white",
            plot_bgcolor="white",
        )

        self._save(fig, "acquisition_trend.html", save)
        return fig

    def plot_acquisition_by_state(
        self,
        state_data: pd.DataFrame,
        save: bool = True,
    ) -> go.Figure:
        _require_columns(
            state_data,
            ["customer_state", "new_customers", "percentage"],
            "plot_acquisition_by_state",
        )

        fig = go.Figure(
            go.Bar(
                x=state_data["customer_state"],
                y=state_data["new_customers"],
                text=[f"{value:.2f}%" for value in state_data["percentage"]],
                textposition="outside",
                marker_color=self.colors["acquisition"],
            )
        )

        fig.update_layout(
            title="Acquisition by State",
            xaxis_title="State",
            yaxis_title="New Customers",
            height=500,
            paper_bgcolor="white",
            plot_bgcolor="white",
        )

        self._save(fig, "acquisition_by_state.html", save)
        return fig

    def plot_acquisition_by_hour(
        self,
        hour_data: pd.DataFrame,
        save: bool = True,
    ) -> go.Figure:
        _require_columns(
            hour_data,
            ["hour_of_day", "new_customers"],
            "plot_acquisition_by_hour",
        )

        fig = go.Figure(
            go.Scatter(
                x=hour_data["hour_of_day"],
                y=hour_data["new_customers"],
                mode="lines+markers",
                line=dict(color=self.colors["acquisition"], width=3),
                marker=dict(size=8),
                fill="tozeroy",
            )
        )

        fig.update_layout(
            title="Acquisition by Hour",
            xaxis_title="Hour of Day",
            yaxis_title="New Customers",
            xaxis=dict(tickmode="linear", tick0=0, dtick=2),
            height=500,
            paper_bgcolor="white",
            plot_bgcolor="white",
        )

        self._save(fig, "acquisition_by_hour.html", save)
        return fig

    def plot_activation_metrics(
        self,
        activation_data: pd.DataFrame,
        save: bool = True,
    ) -> go.Figure:
        _require_columns(
            activation_data,
            [
                "month",
                "activated_users",
                "avg_first_order_value",
                "avg_first_order_items",
                "avg_first_order_rating",
            ],
            "plot_activation_metrics",
        )
        x = _to_datetime_safe(activation_data["month"])

        fig = make_subplots(
            rows=2,
            cols=2,
            subplot_titles=(
                "Activated Users",
                "Avg First Order Value",
                "Avg First Order Items",
                "Avg First Order Rating",
            ),
        )

        metrics = [
            ("activated_users", self.colors["activation"], 1, 1),
            ("avg_first_order_value", self.colors["revenue"], 1, 2),
            ("avg_first_order_items", self.colors["acquisition"], 2, 1),
            ("avg_first_order_rating", self.colors["referral"], 2, 2),
        ]

        for column, color, row, col in metrics:
            fig.add_trace(
                go.Scatter(
                    x=x,
                    y=activation_data[column],
                    mode="lines+markers",
                    line=dict(color=color, width=2),
                    name=column,
                ),
                row=row,
                col=col,
            )

        fig.update_layout(
            title="Activation Metrics",
            height=800,
            showlegend=False,
            paper_bgcolor="white",
            plot_bgcolor="white",
        )

        self._save(fig, "activation_metrics.html", save)
        return fig

    def plot_activation_value_distribution(
        self,
        value_dist: pd.DataFrame,
        save: bool = True,
    ) -> go.Figure:
        _require_columns(
            value_dist,
            ["value_range", "user_count", "percentage"],
            "plot_activation_value_distribution",
        )

        fig = go.Figure(
            go.Bar(
                x=value_dist["value_range"],
                y=value_dist["user_count"],
                text=[f"{pct:.2f}%" for pct in value_dist["percentage"]],
                textposition="outside",
                marker_color=self.colors["activation"],
            )
        )

        fig.update_layout(
            title="First Order Value Distribution",
            xaxis_title="Order Value Range",
            yaxis_title="Users",
            height=500,
            paper_bgcolor="white",
            plot_bgcolor="white",
        )

        self._save(fig, "activation_value_distribution.html", save)
        return fig

    def plot_retention_cohort_heatmap(
        self,
        cohort_data: pd.DataFrame,
        save: bool = True,
    ) -> go.Figure:
        _require_columns(
            cohort_data,
            ["cohort_month", "months_since_first", "retention_rate"],
            "plot_retention_cohort_heatmap",
        )

        pivot_data = cohort_data.pivot_table(
            index="cohort_month",
            columns="months_since_first",
            values="retention_rate",
            aggfunc="mean",
            fill_value=0,
        )

        fig = go.Figure(
            go.Heatmap(
                z=pivot_data.values,
                x=pivot_data.columns,
                y=pivot_data.index.astype(str),
                colorscale="YlOrRd",
                colorbar=dict(title="Retention %"),
                hovertemplate=(
                    "Cohort: %{y}<br>"
                    "Month +%{x}<br>"
                    "Retention: %{z:.2f}%<extra></extra>"
                ),
            )
        )

        fig.update_layout(
            title="Retention Cohort Heatmap",
            xaxis_title="Months Since First Purchase",
            yaxis_title="Cohort Month",
            height=550,
            paper_bgcolor="white",
            plot_bgcolor="white",
        )

        self._save(fig, "retention_cohort_heatmap.html", save)
        return fig

    def plot_retention_repurchase(
        self,
        repurchase_data: pd.DataFrame,
        save: bool = True,
    ) -> go.Figure:
        _require_columns(
            repurchase_data,
            ["order_frequency", "user_count", "percentage"],
            "plot_retention_repurchase",
        )

        fig = make_subplots(specs=[[{"secondary_y": True}]])

        fig.add_trace(
            go.Bar(
                x=repurchase_data["order_frequency"],
                y=repurchase_data["user_count"],
                name="Users",
                marker_color=self.colors["retention"],
            ),
            secondary_y=False,
        )

        fig.add_trace(
            go.Scatter(
                x=repurchase_data["order_frequency"],
                y=repurchase_data["percentage"],
                name="Percentage",
                mode="lines+markers",
                line=dict(color="#c0392b", width=3),
            ),
            secondary_y=True,
        )

        fig.update_layout(
            title="Repurchase Distribution",
            xaxis_title="Order Frequency",
            height=500,
            paper_bgcolor="white",
            plot_bgcolor="white",
        )

        fig.update_yaxes(title_text="Users", secondary_y=False)
        fig.update_yaxes(title_text="Percentage", secondary_y=True)

        self._save(fig, "retention_repurchase.html", save)
        return fig

    def plot_revenue_trend(
        self,
        revenue_data: pd.DataFrame,
        save: bool = True,
    ) -> go.Figure:
        _require_columns(
            revenue_data,
            ["month", "gmv", "avg_order_value", "arpu"],
            "plot_revenue_trend",
        )
        x = _to_datetime_safe(revenue_data["month"])

        fig = make_subplots(
            rows=1,
            cols=2,
            subplot_titles=("Monthly GMV", "AOV and ARPU"),
        )

        fig.add_trace(
            go.Scatter(
                x=x,
                y=revenue_data["gmv"],
                name="GMV",
                mode="lines+markers",
                line=dict(color=self.colors["revenue"], width=3),
                fill="tozeroy",
            ),
            row=1,
            col=1,
        )

        fig.add_trace(
            go.Scatter(
                x=x,
                y=revenue_data["avg_order_value"],
                name="AOV",
                mode="lines+markers",
                line=dict(color="#2980b9", width=2),
            ),
            row=1,
            col=2,
        )

        fig.add_trace(
            go.Scatter(
                x=x,
                y=revenue_data["arpu"],
                name="ARPU",
                mode="lines+markers",
                line=dict(color="#16a085", width=2),
            ),
            row=1,
            col=2,
        )

        fig.update_layout(
            title="Revenue Trend",
            height=500,
            paper_bgcolor="white",
            plot_bgcolor="white",
        )

        self._save(fig, "revenue_trend.html", save)
        return fig

    def plot_revenue_aov_distribution(
        self,
        aov_dist: pd.DataFrame,
        save: bool = True,
    ) -> go.Figure:
        _require_columns(
            aov_dist,
            [
                "aov_range",
                "order_count",
                "order_percentage",
                "revenue_percentage",
            ],
            "plot_revenue_aov_distribution",
        )

        fig = make_subplots(
            rows=1,
            cols=2,
            subplot_titles=("Orders by AOV Range", "Order vs Revenue Share"),
        )

        fig.add_trace(
            go.Bar(
                x=aov_dist["aov_range"],
                y=aov_dist["order_count"],
                name="Orders",
                marker_color=self.colors["revenue"],
            ),
            row=1,
            col=1,
        )

        fig.add_trace(
            go.Bar(
                x=aov_dist["aov_range"],
                y=aov_dist["order_percentage"],
                name="Order %",
                marker_color="#3498db",
            ),
            row=1,
            col=2,
        )

        fig.add_trace(
            go.Bar(
                x=aov_dist["aov_range"],
                y=aov_dist["revenue_percentage"],
                name="Revenue %",
                marker_color="#e67e22",
            ),
            row=1,
            col=2,
        )

        fig.update_layout(
            title="AOV Distribution",
            barmode="group",
            height=500,
            paper_bgcolor="white",
            plot_bgcolor="white",
        )

        self._save(fig, "revenue_aov_distribution.html", save)
        return fig

    def plot_revenue_ltv(
        self, ltv_data: pd.DataFrame, save: bool = True
    ) -> go.Figure:
        _require_columns(
            ltv_data,
            ["ltv_range", "user_count", "avg_ltv"],
            "plot_revenue_ltv",
        )

        fig = make_subplots(specs=[[{"secondary_y": True}]])

        fig.add_trace(
            go.Bar(
                x=ltv_data["ltv_range"],
                y=ltv_data["user_count"],
                name="Users",
                marker_color=self.colors["revenue"],
            ),
            secondary_y=False,
        )

        fig.add_trace(
            go.Scatter(
                x=ltv_data["ltv_range"],
                y=ltv_data["avg_ltv"],
                name="Avg LTV",
                mode="lines+markers",
                line=dict(color="#1f77b4", width=3),
            ),
            secondary_y=True,
        )

        fig.update_layout(
            title="LTV Distribution",
            xaxis_title="LTV Range",
            height=500,
            paper_bgcolor="white",
            plot_bgcolor="white",
        )

        fig.update_yaxes(title_text="Users", secondary_y=False)
        fig.update_yaxes(title_text="Average LTV", secondary_y=True)

        self._save(fig, "revenue_ltv.html", save)
        return fig

    def plot_referral_nps_trend(
        self,
        nps_data: pd.DataFrame,
        save: bool = True,
    ) -> go.Figure:
        _require_columns(nps_data, ["month", "nps_score"], "plot_referral_nps_trend")
        x = _to_datetime_safe(nps_data["month"])

        if {"promoters", "passives", "detractors"}.issubset(nps_data.columns):
            fig = make_subplots(
                rows=2,
                cols=1,
                shared_xaxes=True,
                vertical_spacing=0.12,
                subplot_titles=("Promoters / Passives / Detractors", "NPS Trend"),
            )

            fig.add_trace(
                go.Bar(
                    x=x,
                    y=nps_data["promoters"],
                    name="Promoters",
                    marker_color="#27ae60",
                ),
                row=1,
                col=1,
            )
            fig.add_trace(
                go.Bar(
                    x=x,
                    y=nps_data["passives"],
                    name="Passives",
                    marker_color="#f1c40f",
                ),
                row=1,
                col=1,
            )
            fig.add_trace(
                go.Bar(
                    x=x,
                    y=nps_data["detractors"],
                    name="Detractors",
                    marker_color="#e74c3c",
                ),
                row=1,
                col=1,
            )

            fig.add_trace(
                go.Scatter(
                    x=x,
                    y=nps_data["nps_score"],
                    name="NPS",
                    mode="lines+markers",
                    line=dict(color=self.colors["referral"], width=3),
                ),
                row=2,
                col=1,
            )

            fig.update_layout(barmode="stack")

        else:
            fig = go.Figure(
                go.Scatter(
                    x=x,
                    y=nps_data["nps_score"],
                    mode="lines+markers",
                    line=dict(color=self.colors["referral"], width=3),
                    name="NPS",
                )
            )

        fig.update_layout(
            title="NPS Trend",
            height=650,
            paper_bgcolor="white",
            plot_bgcolor="white",
        )

        self._save(fig, "referral_nps_trend.html", save)
        return fig

    def plot_referral_satisfaction(
        self,
        satisfaction_data: pd.DataFrame,
        save: bool = True,
    ) -> go.Figure:
        _require_columns(
            satisfaction_data,
            ["review_score", "review_count"],
            "plot_referral_satisfaction",
        )

        if "month" in satisfaction_data.columns:
            pivot_data = satisfaction_data.pivot_table(
                index="month",
                columns="review_score",
                values="review_count",
                aggfunc="sum",
                fill_value=0,
            )
            x = _to_datetime_safe(pivot_data.index.to_series())

            fig = go.Figure()
            for score in sorted(pivot_data.columns):
                fig.add_trace(
                    go.Bar(
                        x=x,
                        y=pivot_data[score],
                        name=f"Score {int(score)}",
                    )
                )

            fig.update_layout(barmode="stack")
            fig.update_xaxes(title="Month")
            fig.update_yaxes(title="Review Count")

        else:
            grouped = (
                satisfaction_data
                .groupby("review_score", as_index=False)
                .agg(review_count=("review_count", "sum"))
                .sort_values(by="review_score")
            )

            fig = go.Figure(
                go.Bar(
                    x=grouped["review_score"],
                    y=grouped["review_count"],
                    marker_color=self.colors["referral"],
                )
            )

            fig.update_xaxes(title="Review Score")
            fig.update_yaxes(title="Review Count")

        fig.update_layout(
            title="Customer Satisfaction Distribution",
            height=500,
            paper_bgcolor="white",
            plot_bgcolor="white",
        )

        self._save(fig, "referral_satisfaction.html", save)
        return fig

    def plot_retention_lifecycle(
        self,
        lifecycle_data: pd.DataFrame,
        save: bool = True,
    ) -> go.Figure:
        _require_columns(
            lifecycle_data,
            ["lifecycle_stage", "user_count", "avg_orders", "avg_total_spent", "percentage"],
            "plot_retention_lifecycle",
        )

        fig = make_subplots(specs=[[{"secondary_y": True}]])

        fig.add_trace(
            go.Bar(
                x=lifecycle_data["lifecycle_stage"],
                y=lifecycle_data["user_count"],
                name="Users",
                text=[f"{pct:.1f}%" for pct in lifecycle_data["percentage"]],
                textposition="outside",
                marker_color=self.colors["retention"],
            ),
            secondary_y=False,
        )

        fig.add_trace(
            go.Scatter(
                x=lifecycle_data["lifecycle_stage"],
                y=lifecycle_data["avg_total_spent"],
                name="Avg Total Spent",
                mode="lines+markers",
                line=dict(color=self.colors["revenue"], width=3),
                marker=dict(size=8),
            ),
            secondary_y=True,
        )

        fig.update_layout(
            title="User Lifecycle Distribution",
            xaxis_title="Lifecycle Stage",
            height=500,
            paper_bgcolor="white",
            plot_bgcolor="white",
        )

        fig.update_yaxes(title_text="Users", secondary_y=False)
        fig.update_yaxes(title_text="Avg Total Spent (R$)", secondary_y=True)

        self._save(fig, "retention_lifecycle.html", save)
        return fig

    def create_dashboard(
        self,
        metrics: Dict[str, pd.DataFrame],
        save: bool = True,
    ) -> Dict[str, go.Figure]:
        """Build all AARRR figures from a metrics dictionary."""
        figures: Dict[str, go.Figure] = {}

        method_map = {
            "funnel_overview": self.plot_funnel,
            "acquisition_monthly": self.plot_acquisition_trend,
            "acquisition_by_state": self.plot_acquisition_by_state,
            "acquisition_by_hour": self.plot_acquisition_by_hour,
            "activation_first_order": self.plot_activation_metrics,
            "activation_value_distribution": self.plot_activation_value_distribution,
            "retention_cohort": self.plot_retention_cohort_heatmap,
            "retention_repurchase": self.plot_retention_repurchase,
            "retention_lifecycle": self.plot_retention_lifecycle,
            "revenue_monthly_gmv": self.plot_revenue_trend,
            "revenue_aov_distribution": self.plot_revenue_aov_distribution,
            "revenue_ltv": self.plot_revenue_ltv,
            "referral_nps": self.plot_referral_nps_trend,
            "referral_satisfaction": self.plot_referral_satisfaction,
        }

        for key, method in method_map.items():
            if key in metrics and not metrics[key].empty:
                figures[key] = method(metrics[key], save=save)

        return figures


class RFMCharts:
    """Chart helper for RFM and clustering analysis."""

    _SEGMENT_COLORS = [
        "#e74c3c", "#e67e22", "#f1c40f", "#2ecc71", "#1abc9c",
        "#3498db", "#9b59b6", "#34495e", "#95a5a6", "#d35400", "#c0392b",
    ]

    def __init__(self, output_dir: str = "reports/figures") -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.colors = {
            "recency": "#3498db",
            "frequency": "#2ecc71",
            "monetary": "#e74c3c",
            "cluster": "#9b59b6",
        }

    def _save(self, fig: go.Figure, filename: str, save: bool) -> None:
        if save:
            fig.write_html(self.output_dir / filename)

    # ------------------------------------------------------------------
    # 1. RFM distribution (existing, kept as-is)
    # ------------------------------------------------------------------

    def plot_rfm_distribution(
        self,
        rfm_data: pd.DataFrame,
        save: bool = True,
    ) -> go.Figure:
        _require_columns(
            rfm_data,
            ["recency_days", "frequency", "monetary"],
            "plot_rfm_distribution",
        )

        fig = px.scatter_3d(
            rfm_data,
            x="recency_days",
            y="frequency",
            z="monetary",
            color="monetary",
            color_continuous_scale="Viridis",
            opacity=0.6,
            title="RFM 3D Distribution",
        )

        fig.update_layout(height=650, paper_bgcolor="white")
        self._save(fig, "rfm_3d_distribution.html", save)
        return fig

    # ------------------------------------------------------------------
    # 2. RFM score distribution (R / F / M score bar charts)
    # ------------------------------------------------------------------

    def plot_rfm_score_distribution(
        self,
        score_data: pd.DataFrame,
        save: bool = True,
    ) -> go.Figure:
        _require_columns(
            score_data,
            ["metric_type", "score", "user_count", "percentage"],
            "plot_rfm_score_distribution",
        )

        metric_types = score_data["metric_type"].unique()
        n_metrics = len(metric_types)
        fig = make_subplots(
            rows=1,
            cols=n_metrics,
            subplot_titles=[m.replace("_", " ") for m in metric_types],
        )

        color_map = {
            "R_Score": self.colors["recency"],
            "F_Score": self.colors["frequency"],
            "M_Score": self.colors["monetary"],
        }

        for idx, metric in enumerate(metric_types, 1):
            subset = score_data[score_data["metric_type"] == metric].sort_values("score")
            fig.add_trace(
                go.Bar(
                    x=subset["score"],
                    y=subset["user_count"],
                    text=[f"{p:.1f}%" for p in subset["percentage"]],
                    textposition="outside",
                    marker_color=color_map.get(metric, "#636efa"),
                    name=metric,
                    showlegend=False,
                ),
                row=1,
                col=idx,
            )

        fig.update_layout(
            title="RFM Score Distribution",
            height=450,
            paper_bgcolor="white",
            plot_bgcolor="white",
        )

        self._save(fig, "rfm_score_distribution.html", save)
        return fig

    # ------------------------------------------------------------------
    # 3. Segment overview (users + revenue dual-axis)
    # ------------------------------------------------------------------

    def plot_segment_overview(
        self,
        segment_data: pd.DataFrame,
        save: bool = True,
    ) -> go.Figure:
        _require_columns(
            segment_data,
            ["segment_label", "user_count", "total_revenue"],
            "plot_segment_overview",
        )

        ordered = segment_data.sort_values("user_count", ascending=False)
        fig = make_subplots(specs=[[{"secondary_y": True}]])

        fig.add_trace(
            go.Bar(
                x=ordered["segment_label"],
                y=ordered["user_count"],
                name="Users",
                text=[f"{v:,}" for v in ordered["user_count"]],
                textposition="outside",
                marker_color="#3498db",
            ),
            secondary_y=False,
        )

        fig.add_trace(
            go.Scatter(
                x=ordered["segment_label"],
                y=ordered["total_revenue"],
                name="Total Revenue",
                mode="lines+markers",
                line=dict(color="#e74c3c", width=3),
                marker=dict(size=10),
            ),
            secondary_y=True,
        )

        fig.update_layout(
            title="RFM Segment Overview",
            xaxis_title="Segment",
            height=550,
            paper_bgcolor="white",
            plot_bgcolor="white",
            hovermode="x unified",
        )

        fig.update_yaxes(title_text="Users", secondary_y=False)
        fig.update_yaxes(title_text="Total Revenue (R$)", secondary_y=True)

        self._save(fig, "rfm_segment_overview.html", save)
        return fig

    # ------------------------------------------------------------------
    # 4. Segment comparison radar / grouped bar
    # ------------------------------------------------------------------

    def plot_segment_comparison(
        self,
        segment_data: pd.DataFrame,
        save: bool = True,
    ) -> go.Figure:
        _require_columns(
            segment_data,
            ["segment_label", "avg_recency", "avg_frequency", "avg_monetary"],
            "plot_segment_comparison",
        )

        fig = make_subplots(
            rows=1,
            cols=3,
            subplot_titles=("Avg Recency", "Avg Frequency", "Avg Monetary"),
        )

        ordered = segment_data.sort_values("avg_monetary", ascending=False)

        for col_idx, (column, color) in enumerate(
            [
                ("avg_recency", self.colors["recency"]),
                ("avg_frequency", self.colors["frequency"]),
                ("avg_monetary", self.colors["monetary"]),
            ],
            1,
        ):
            fig.add_trace(
                go.Bar(
                    x=ordered["segment_label"],
                    y=ordered[column],
                    marker_color=color,
                    name=column,
                    showlegend=False,
                ),
                row=1,
                col=col_idx,
            )

        fig.update_layout(
            title="Segment RFM Comparison",
            height=500,
            paper_bgcolor="white",
            plot_bgcolor="white",
        )

        self._save(fig, "rfm_segment_comparison.html", save)
        return fig

    # ------------------------------------------------------------------
    # 5. K-Means 3D scatter
    # ------------------------------------------------------------------

    def plot_kmeans_3d(
        self,
        clustered_data: pd.DataFrame,
        save: bool = True,
    ) -> go.Figure:
        _require_columns(
            clustered_data,
            ["recency_days", "frequency", "monetary", "kmeans_cluster"],
            "plot_kmeans_3d",
        )

        # Sample for performance if data is large.
        if len(clustered_data) > 5000:
            plot_df = clustered_data.sample(n=5000, random_state=42)
        else:
            plot_df = clustered_data

        fig = px.scatter_3d(
            plot_df,
            x="recency_days",
            y="frequency",
            z="monetary",
            color=plot_df["kmeans_cluster"].astype(str),
            opacity=0.6,
            title="K-Means Clustering 3D View",
            labels={"color": "Cluster"},
        )

        fig.update_layout(height=700, paper_bgcolor="white")
        self._save(fig, "kmeans_3d.html", save)
        return fig

    # ------------------------------------------------------------------
    # 6. K-Means elbow / silhouette chart
    # ------------------------------------------------------------------

    def plot_kmeans_elbow(
        self,
        elbow_data: Dict,
        save: bool = True,
    ) -> go.Figure:
        """Plot elbow chart from ``find_optimal_k`` results dict.

        Expected keys: ``k_values``, ``inertia``, ``silhouette``,
        ``davies_bouldin``.
        """
        for key in ("k_values", "inertia", "silhouette"):
            if key not in elbow_data:
                raise ValueError(f"plot_kmeans_elbow is missing required key: {key}")

        fig = make_subplots(
            rows=1,
            cols=2,
            subplot_titles=("Inertia (Elbow)", "Silhouette Score"),
        )

        fig.add_trace(
            go.Scatter(
                x=elbow_data["k_values"],
                y=elbow_data["inertia"],
                mode="lines+markers",
                line=dict(color="#e74c3c", width=2),
                name="Inertia",
            ),
            row=1,
            col=1,
        )

        fig.add_trace(
            go.Scatter(
                x=elbow_data["k_values"],
                y=elbow_data["silhouette"],
                mode="lines+markers",
                line=dict(color="#2ecc71", width=2),
                name="Silhouette",
            ),
            row=1,
            col=2,
        )

        fig.update_layout(
            title="K-Means: Optimal K Selection",
            height=450,
            paper_bgcolor="white",
            plot_bgcolor="white",
        )

        self._save(fig, "kmeans_elbow.html", save)
        return fig

    # ------------------------------------------------------------------
    # 7. Cluster profiles (bar chart per cluster)
    # ------------------------------------------------------------------

    def plot_cluster_profiles(
        self,
        cluster_stats: pd.DataFrame,
        save: bool = True,
    ) -> go.Figure:
        _require_columns(
            cluster_stats,
            ["user_count", "recency_days_mean", "frequency_mean", "monetary_mean"],
            "plot_cluster_profiles",
        )

        label_col = (
            "cluster_label"
            if "cluster_label" in cluster_stats.columns
            else "kmeans_cluster"
        )
        labels = cluster_stats[label_col].astype(str)

        fig = make_subplots(
            rows=2,
            cols=2,
            subplot_titles=(
                "User Count",
                "Avg Recency (days)",
                "Avg Frequency",
                "Avg Monetary (R$)",
            ),
        )

        specs = [
            ("user_count", "#3498db", 1, 1),
            ("recency_days_mean", self.colors["recency"], 1, 2),
            ("frequency_mean", self.colors["frequency"], 2, 1),
            ("monetary_mean", self.colors["monetary"], 2, 2),
        ]

        for column, color, row, col in specs:
            fig.add_trace(
                go.Bar(
                    x=labels,
                    y=cluster_stats[column],
                    marker_color=color,
                    name=column,
                    showlegend=False,
                ),
                row=row,
                col=col,
            )

        fig.update_layout(
            title="K-Means Cluster Profiles",
            height=700,
            paper_bgcolor="white",
            plot_bgcolor="white",
        )

        self._save(fig, "kmeans_cluster_profiles.html", save)
        return fig

    # ------------------------------------------------------------------
    # 8. RFM heatmap (avg R/F/M scores per segment)
    # ------------------------------------------------------------------

    def plot_rfm_heatmap(
        self,
        segment_data: pd.DataFrame,
        save: bool = True,
    ) -> go.Figure:
        _require_columns(
            segment_data,
            ["segment_label", "avg_r_score", "avg_f_score", "avg_m_score"],
            "plot_rfm_heatmap",
        )

        ordered = segment_data.sort_values("avg_r_score", ascending=False)
        z = ordered[["avg_r_score", "avg_f_score", "avg_m_score"]].values

        fig = go.Figure(
            go.Heatmap(
                z=z,
                x=["R Score", "F Score", "M Score"],
                y=ordered["segment_label"],
                colorscale="RdYlGn",
                colorbar=dict(title="Score"),
                hovertemplate=(
                    "Segment: %{y}<br>"
                    "%{x}: %{z:.2f}<extra></extra>"
                ),
            )
        )

        fig.update_layout(
            title="RFM Score Heatmap by Segment",
            height=500,
            paper_bgcolor="white",
            plot_bgcolor="white",
        )

        self._save(fig, "rfm_heatmap.html", save)
        return fig

    # ------------------------------------------------------------------
    # 9. Dashboard assemblers
    # ------------------------------------------------------------------

    def create_rfm_dashboard(
        self,
        data: Dict[str, pd.DataFrame],
        save: bool = True,
    ) -> Dict[str, go.Figure]:
        """Build all RFM figures from a data dictionary."""
        figures: Dict[str, go.Figure] = {}

        method_map = {
            "rfm_metrics": self.plot_rfm_distribution,
            "score_distribution": self.plot_rfm_score_distribution,
            "segment_summary": self.plot_segment_overview,
        }

        for key, method in method_map.items():
            if key in data and not data[key].empty:
                figures[key] = method(data[key], save=save)

        # Segment comparison and heatmap both use segment_summary.
        if "segment_summary" in data and not data["segment_summary"].empty:
            ss = data["segment_summary"]
            if {"avg_recency", "avg_frequency", "avg_monetary"}.issubset(ss.columns):
                figures["segment_comparison"] = self.plot_segment_comparison(ss, save=save)
            if {"avg_r_score", "avg_f_score", "avg_m_score"}.issubset(ss.columns):
                figures["rfm_heatmap"] = self.plot_rfm_heatmap(ss, save=save)

        return figures

    def create_kmeans_dashboard(
        self,
        clustered_data: pd.DataFrame | None = None,
        elbow_data: Dict | None = None,
        cluster_stats: pd.DataFrame | None = None,
        save: bool = True,
    ) -> Dict[str, go.Figure]:
        """Build all K-Means figures from clustering results."""
        figures: Dict[str, go.Figure] = {}

        if clustered_data is not None and not clustered_data.empty:
            figures["kmeans_3d"] = self.plot_kmeans_3d(clustered_data, save=save)

        if elbow_data is not None:
            figures["kmeans_elbow"] = self.plot_kmeans_elbow(elbow_data, save=save)

        if cluster_stats is not None and not cluster_stats.empty:
            figures["cluster_profiles"] = self.plot_cluster_profiles(cluster_stats, save=save)

        return figures
