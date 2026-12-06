"""
CultureRoute EDA Starter Script
Demonstrates basic data analysis & visualization using pandas, numpy, matplotlib, and seaborn.
"""

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

# Set clean visualization style
sns.set_theme(style="whitegrid", palette="muted")
plt.rcParams.update({"font.size": 11, "figure.autolayout": True})

# Ensure output directory exists
os.makedirs("eda_plots", exist_ok=True)

# ------------------------------------------------------------------------------
# 1. Load Data
# ------------------------------------------------------------------------------
poi_df = pd.read_csv("data_csv/activities_poi.csv")
cities_df = pd.read_csv("data_csv/cities.csv")
travel_df = pd.read_csv("data_csv/poi_travel_matrix.csv")
interactions_df = pd.read_csv("data_csv/user_interactions.csv")

print("Data Loaded Successfully:")
print(f" - Attractions (activities_poi): {poi_df.shape}")
print(f" - Travel Matrix: {travel_df.shape}")
print(f" - Cities: {cities_df.shape}")
print(f" - User Interactions: {interactions_df.shape}\n")

# ------------------------------------------------------------------------------
# Plot 1: Top Attraction Categories (Count Plot)
# ------------------------------------------------------------------------------
plt.figure(figsize=(10, 5))
order = poi_df["poi_category"].value_counts().index
sns.countplot(data=poi_df, y="poi_category", order=order, hue="poi_category", legend=False, palette="viridis")
plt.title("Distribution of Attractions by Category", fontsize=14, weight="bold")
plt.xlabel("Number of Attractions")
plt.ylabel("Category")
plt.savefig("eda_plots/1_category_distribution.png", dpi=300)
plt.close()
print("Saved: eda_plots/1_category_distribution.png")

# ------------------------------------------------------------------------------
# Plot 2: Popularity Score vs. Value Score (Scatter Plot with Category Hue)
# ------------------------------------------------------------------------------
plt.figure(figsize=(9, 6))
top_cats = poi_df["poi_category"].value_counts().head(5).index
filtered_poi = poi_df[poi_df["poi_category"].isin(top_cats)]

sns.scatterplot(
    data=filtered_poi,
    x="popularity_score",
    y="value_score",
    hue="poi_category",
    alpha=0.7,
    s=70,
)
plt.title("Attraction Popularity vs. Value Score (Top 5 Categories)", fontsize=14, weight="bold")
plt.xlabel("Popularity Score (1-100)")
plt.ylabel("Value Score (1-100)")
plt.savefig("eda_plots/2_popularity_vs_value.png", dpi=300)
plt.close()
print("Saved: eda_plots/2_popularity_vs_value.png")

# ------------------------------------------------------------------------------
# Plot 3: Carbon Footprint by Travel Mode (Box Plot)
# ------------------------------------------------------------------------------
plt.figure(figsize=(8, 5))
sns.boxplot(
    data=travel_df,
    x="mode",
    y="carbon_kg",
    hue="mode",
    legend=False,
    palette="Set2",
    showmeans=True,
    meanprops={"marker": "o", "markerfacecolor": "white", "markeredgecolor": "black"},
)
plt.title("Carbon Footprint (kg CO2) per Leg Across Travel Modes", fontsize=14, weight="bold")
plt.xlabel("Transport Mode")
plt.ylabel("Carbon (kg)")
plt.savefig("eda_plots/3_carbon_by_travel_mode.png", dpi=300)
plt.close()
print("Saved: eda_plots/3_carbon_by_travel_mode.png")

# ------------------------------------------------------------------------------
# Plot 4: Correlation Heatmap of Attraction Metrics
# ------------------------------------------------------------------------------
plt.figure(figsize=(8, 6))
numeric_cols = [
    "typical_duration_minutes",
    "carbon_kg",
    "popularity_score",
    "value_score",
    "has_xr_scene",
]
corr_matrix = poi_df[numeric_cols].corr()

sns.heatmap(corr_matrix, annot=True, cmap="coolwarm", fmt=".2f", vmin=-1, vmax=1, square=True)
plt.title("Correlation Matrix of Numerical Attraction Metrics", fontsize=14, weight="bold")
plt.savefig("eda_plots/4_correlation_heatmap.png", dpi=300)
plt.close()
print("Saved: eda_plots/4_correlation_heatmap.png")

# ------------------------------------------------------------------------------
# Plot 5: User Interaction Types Breakdown (Bar Plot)
# ------------------------------------------------------------------------------
plt.figure(figsize=(8, 4))
action_counts = interactions_df["interaction_type"].value_counts().reset_index()
action_counts.columns = ["interaction_type", "count"]

sns.barplot(data=action_counts, x="interaction_type", y="count", hue="interaction_type", legend=False, palette="rocket")
plt.title("Frequency of User Interaction Types", fontsize=14, weight="bold")
plt.xlabel("Interaction Type")
plt.ylabel("Total Occurrences")
plt.savefig("eda_plots/5_user_interactions.png", dpi=300)
plt.close()
print("Saved: eda_plots/5_user_interactions.png")

print("\nAll 5 starter plots generated successfully in ./eda_plots/")
