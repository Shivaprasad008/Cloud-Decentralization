import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np

class GraphPlotter:
    def __init__(self, metrics_df, class_performance_dfs):
        self.metrics_df = metrics_df
        self.class_performance_dfs = class_performance_dfs

    def plot_all(self):
        # 1. Plot overall performance (Accuracy, Precision, Recall, F1)
        melted_df = self.metrics_df.melt(id_vars='Algorithm', 
                                    value_vars=['Accuracy', 'Precision', 'Recall', 'F1-Score', 'Sensitivity', 'Specificity'],
                                    var_name='Metric', value_name='Score')

        plt.figure(figsize=(10, 6))
        sns.barplot(x='Algorithm', y='Score', hue='Metric', data=melted_df)
        plt.title('Overall Classifier Performance Comparison')
        plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.show()

        # 2. Plot one more graph: Accuracy comparison only
        plt.figure(figsize=(8, 5))
        sns.barplot(x='Algorithm', y='Accuracy', data=self.metrics_df)
        plt.title('Accuracy Comparison across Algorithms')
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.show()

        # 3. Plot per-class precision for each algorithm
        for algo_name, class_df in self.class_performance_dfs.items():
            class_df_trimmed = class_df.loc[~class_df.index.isin(['accuracy', 'macro avg', 'weighted avg'])]
            plt.figure(figsize=(8, 4))
            sns.barplot(x=class_df_trimmed.index, y='precision', data=class_df_trimmed)
            plt.title(f'Precision per class: {algo_name}')
            plt.xticks(rotation=45)
            plt.tight_layout()
            plt.show()
