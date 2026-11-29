# Author: Cassidy Anderson
"""ECG anomaly explorer.

Run with:  streamlit run ecgapp.py
Keep the four app_* files saved by the notebook in the same folder as this file.
"""
import json
import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from sklearn.metrics import roc_auc_score, roc_curve

AUTHOR = "Cassidy Anderson"

st.set_page_config(page_title="ECG Anomaly Detection Explorer", layout="wide")


needed = ["app_test_results.csv", "app_summary.json", "app_sample_ecgs.npz", "app_sample_info.csv"]
missing = [name for name in needed if not os.path.exists(name)]
if len(missing) > 0:
    st.error("Missing files: " + ", ".join(missing) + ". Put them in the same folder as ecgapp.py.")
    st.stop()

results = pd.read_csv("app_test_results.csv", index_col="ecg_id")       # one row per test ECG
sample_info = pd.read_csv("app_sample_info.csv", index_col="ecg_id")    # the 50 sample ECGs
samples = np.load("app_sample_ecgs.npz")                                # their signals
with open("app_summary.json") as f:
    summary = json.load(f)                                              # thresholds and a few numbers

# Show the age ranges in their natural order, not alphabetical order.
age_order = ["under 40", "40-59", "60-74", "75 and over"]
results["age_range"] = pd.Categorical(results["age_range"], categories=age_order, ordered=True)

MODELS = {"PCA baseline": "pca_score", "Autoencoder": "ae_score"}
THRESHOLDS = {"pca_score": summary["pca_threshold"], "ae_score": summary["ae_threshold"]}


def auroc_by_group(data, score_column, group_column):
    """AUROC computed separately inside each group (for example, each sex)."""
    rows = []
    for group, part in data.groupby(group_column, observed=True):
        rows.append({group_column: group,
                     "normal": int((part["label"] == 0).sum()),
                     "abnormal": int((part["label"] == 1).sum()),
                     "AUROC": roc_auc_score(part["label"], part[score_column])})
    return pd.DataFrame(rows)


def age_adjusted_auroc(data, score_column):
    """AUROC within each age range, averaged. A range with more ECGs counts for more."""
    by_age = auroc_by_group(data, score_column, "age_range")
    weights = by_age["normal"] * by_age["abnormal"]
    return (by_age["AUROC"] * weights).sum() / weights.sum()


def threshold_note(score, threshold):
    """A short green or red note saying which side of the alert threshold a score is on."""
    if score > threshold:
        return ":red[above alert threshold]"
    return ":green[below alert threshold]"

def page_explore():
    st.title("Explore Sample ECGs")
    st.write(
        "Pick a sample ECG from the test ECGs. Two models were fit only on normal ECGs: "
        "a neural network (an autoencoder) and a simpler method (PCA). Each rebuilds the ECG from a "
        "small summary. The worse the rebuild, the higher the anomaly score, and the less the ECG "
        "looks like the normal ECGs the model studied."
    )
    st.caption("The 50 samples are 25 normal and 25 abnormal ECGs picked at random from the test ECGs.")

    ids = samples["ecg_ids"]

    # The text shown in the dropdown, for example: ECG 15901 (age 63, male)
    def describe(position):
        info = sample_info.loc[ids[position]]
        age = info["age_clean"]
        if pd.isna(age):
            age_text = "unknown"
        elif age >= 90:
            age_text = "90+"
        else:
            age_text = str(int(age))
        return f"ECG {ids[position]} (age {age_text}, {info['sex_label']})"

    position = st.selectbox("Sample ECG", range(len(ids)), format_func=describe)
    info = sample_info.loc[ids[position]]
    scores = results.loc[ids[position]]

    # The two scores, and whether each is above its alert threshold.
    col1, col2, col3 = st.columns(3)
    col1.metric("PCA baseline score", f"{scores['pca_score']:.3f}")
    col1.markdown(threshold_note(scores["pca_score"], THRESHOLDS["pca_score"]))
    col2.metric("Autoencoder score", f"{scores['ae_score']:.3f}")
    col2.markdown(threshold_note(scores["ae_score"], THRESHOLDS["ae_score"]))
    with col3:
        if st.checkbox("Reveal the recorded diagnosis"):
            label_text = "abnormal" if info["label"] == 1 else "normal"
            st.write(f"Recorded as **{label_text}** ({info['superclasses']})")
        else:
            st.caption("Hidden so you can judge the scores first.")

    st.caption(
        f"Alert thresholds (95% of normal ECGs in the validation group score below them): "
        f"PCA {summary['pca_threshold']:.3f}, autoencoder {summary['ae_threshold']:.3f}. "
        "Scores are measured on standardized ECG values, not millivolts."
    )

    lead_names = [str(name) for name in samples["lead_names"]]
    lead = st.selectbox("Lead", lead_names, index=lead_names.index("II"))
    j = lead_names.index(lead)
    seconds = np.arange(1000) / 100

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=seconds, y=samples["recorded"][position, j],
                             name="recorded", line=dict(width=2)))
    fig.add_trace(go.Scatter(x=seconds, y=samples["ae_rebuilt"][position, j],
                             name="autoencoder", line=dict(dash="dot")))
    fig.add_trace(go.Scatter(x=seconds, y=samples["pca_rebuilt"][position, j],
                             name="PCA", line=dict(dash="dash")))
    fig.update_layout(title=f"Lead {lead}: recorded vs. rebuilt", xaxis_title="seconds",
                      yaxis_title="millivolts", height=380, legend=dict(orientation="h"))
    st.plotly_chart(fig, width="stretch")


def page_performance():
    st.title("Model Performance on the Test ECGs")
    st.write(
        f"{len(results):,} ECGs that the models never saw during training or tuning. "
        "No patient appears in more than one group."
    )

    drop_noisy = st.checkbox("Leave out ECGs with a signal-quality note (noise, drift, electrode problems)")
    if drop_noisy:
        data = results[~results["has_noise_flag"]]
    else:
        data = results
    st.caption(f"{len(data):,} ECGs shown: {(data['label'] == 0).sum():,} normal, "
               f"{(data['label'] == 1).sum():,} abnormal.")


    st.subheader("How well do the scores separate normal from abnormal ECGs?")
    st.caption(
        "AUROC is the chance that a random abnormal ECG scores higher than a random normal one: "
        "0.5 is a coin flip and 1.0 is perfect. The age-stratified AUROC compares ECGs only within "
        "the same age range, because the abnormal ECGs come from older patients."
    )

    fig = go.Figure()
    table_rows = []
    for name, column in MODELS.items():
        false_alarms, caught, cutoffs = roc_curve(data["label"], data[column])
        auroc = roc_auc_score(data["label"], data[column])
        fig.add_trace(go.Scatter(x=false_alarms, y=caught, name=f"{name} (AUROC {auroc:.3f})"))
        table_rows.append({"model": name,
                           "AUROC": round(auroc, 3),
                           "age-stratified AUROC": round(age_adjusted_auroc(data, column), 3)})
    fig.add_trace(go.Scatter(x=[0, 1], y=[0, 1], name="coin flip", line=dict(dash="dash", color="gray")))
    fig.update_layout(xaxis_title="normal ECGs wrongly flagged", yaxis_title="abnormal ECGs caught", height=380)
    st.plotly_chart(fig, width="stretch")
    st.dataframe(pd.DataFrame(table_rows), hide_index=True)

    st.write(
        f"The autoencoder was trained {summary['ae_seeds_trained']} times from different random starts. "
        f"Its test AUROC averaged {summary['ae_mean_auroc']} (spread {summary['ae_sd_auroc']}). "
        f"The app shows the network from random start {summary['ae_seed_kept']}. "
        f"The PCA baseline keeps {summary['pca_patterns']} patterns."
    )

    st.subheader("Choose an alert threshold")
    st.write("A lower threshold catches more abnormal ECGs but also flags more normal ones. "
             "Move the slider to see the trade-off.")
    st.caption("This slider is for exploring test results, not for choosing a clinical threshold.")

    model_name = st.selectbox("Model", list(MODELS))
    column = MODELS[model_name]

    low = float(data[column].quantile(0.01))
    high = float(data[column].quantile(0.99))
    start = min(max(THRESHOLDS[column], low), high)       # begin at the saved threshold
    threshold = st.slider("Flag an ECG as abnormal when its score is above", min_value=low,
                          max_value=high, value=start, format="%.3f")

    flagged = data[column] > threshold
    is_abnormal = data["label"] == 1
    caught = int((flagged & is_abnormal).sum())            # abnormal, flagged
    missed = int((~flagged & is_abnormal).sum())           # abnormal, not flagged
    false_alarms = int((flagged & ~is_abnormal).sum())     # normal, flagged
    left_alone = int((~flagged & ~is_abnormal).sum())      # normal, not flagged

    col1, col2 = st.columns(2)
    col1.metric("Sensitivity (abnormal ECGs caught)", f"{100 * caught / (caught + missed):.1f}%")
    col2.metric("Specificity (normal ECGs left alone)", f"{100 * left_alone / (left_alone + false_alarms):.1f}%")
    st.dataframe(pd.DataFrame([[left_alone, false_alarms], [missed, caught]],
                              index=["actually normal", "actually abnormal"],
                              columns=["not flagged", "flagged"]))

    st.subheader("Does it work equally well across groups?")
    left, right = st.columns(2)
    left.write("By sex")
    left.dataframe(auroc_by_group(data, column, "sex_label").round(3), hide_index=True)
    right.write("By age range")
    right.dataframe(auroc_by_group(data, column, "age_range").round(3), hide_index=True)
    st.caption("Small groups, such as the 48 abnormal ECGs under 40, give uncertain results.")

st.sidebar.header("ECG Anomaly Detection Explorer")
st.sidebar.write(
    "Use Explore Sample ECGs to compare a recording with each model's rebuild. "
    "Use Model performance to compare the two models and try different alert thresholds."
)
pages = {"Explore Sample ECGs": page_explore, "Model performance": page_performance}
choice = st.sidebar.radio("Page", list(pages))
st.sidebar.caption(f"Data: PTB-XL v1.0.3 (PhysioNet, CC BY 4.0), Wagner et al. 2020. App by {AUTHOR}. "
                   "Course project and research demo, not a medical device.")
pages[choice]()