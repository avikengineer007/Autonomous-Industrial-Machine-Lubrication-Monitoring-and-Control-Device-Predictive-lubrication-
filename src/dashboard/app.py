"""Stage 6: Benchtop Lubrication Monitoring & Control Dashboard (Dash)."""

from dash import Dash, html, dcc, Input, Output
import plotly.graph_objs as go
from src.sim.rig_simulator import BearingRigSimulator
from src.models.features import extract_vibration_features

app = Dash(__name__)
sim = BearingRigSimulator(seed=100)
history = {"t": [], "temp": [], "hf": [], "res": []}

app.layout = html.Div(
    style={"fontFamily": "sans-serif", "padding": "20px", "maxWidth": "960px", "margin": "auto"},
    children=[
        html.H2("Autonomous Bearing Lubrication Monitor (Benchtop Prototype)"),
        html.Div(id="status-banner", style={"padding": "10px", "background": "#eef", "marginBottom": "12px"}),
        dcc.Graph(id="telemetry-graph"),
        dcc.Interval(id="tick", interval=1000, n_intervals=0),
    ],
)


@app.callback(
    [Output("status-banner", "children"), Output("telemetry-graph", "figure")],
    [Input("tick", "n_intervals")],
)
def update(_n):
    obs = sim.step(0.0)
    feats = extract_vibration_features(obs.vibration, sim.cfg.sample_rate_hz, obs.rpm)
    history["t"].append(obs.time_sec)
    history["temp"].append(obs.bearing_temp_c)
    history["hf"].append(feats["band_hf_friction"])
    history["res"].append(obs.reservoir_ml)

    banner = (
        f"State: {obs.health_state.value} | TTL: {obs.ttl_min:.1f} min | "
        f"RPM: {obs.rpm:.0f} | Bearing Temp: {obs.bearing_temp_c:.1f} C | "
        f"Reservoir: {obs.reservoir_ml:.2f} mL"
    )
    fig = go.Figure(
        data=[
            go.Scatter(x=history["t"][-60:], y=history["temp"][-60:], name="Bearing Temp (C)"),
            go.Scatter(x=history["t"][-60:], y=history["hf"][-60:], name="HF Friction Power", yaxis="y2"),
        ],
        layout=go.Layout(
            title="Live Bearing Telemetry",
            xaxis={"title": "Time (s)"},
            yaxis={"title": "Temp (C)"},
            yaxis2={"title": "HF Power", "overlaying": "y", "side": "right"},
        ),
    )
    return banner, fig


if __name__ == "__main__":
    app.run(debug=False, port=8050)
