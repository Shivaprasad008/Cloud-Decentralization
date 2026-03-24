import pandas as pd
import numpy as np
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix, classification_report, roc_auc_score
import tkinter as tk

class MetricsCalculator:
    def __init__(self, categories, text_widget=None):
        self.categories = categories
        self.text_widget = text_widget
        self.metrics_df = pd.DataFrame(columns=['Algorithm', 'Accuracy', 'Precision', 'Recall', 'F1-Score', 'Sensitivity', 'Specificity', 'AUC'])
        self.class_performance_dfs = {}

    def calculate_metrics(self, algo_name, y_pred, y_true, y_scores=None):
        accuracy = accuracy_score(y_true, y_pred) * 100
        precision = precision_score(y_true, y_pred, average='macro', zero_division=0) * 100
        recall = recall_score(y_true, y_pred, average='macro', zero_division=0) * 100
        f1 = f1_score(y_true, y_pred, average='macro', zero_division=0) * 100
        
        conf_matrix = confusion_matrix(y_true, y_pred)
        
        # Binary case specific
        if len(self.categories) == 2:
            tn, fp, fn, tp = conf_matrix.ravel()
            sensitivity = (tp / (tp + fn)) * 100 if (tp + fn) > 0 else 0
            specificity = (tn / (tn + fp)) * 100 if (tn + fp) > 0 else 0
        else:
            # Multi-class: Macro-average of per-class sensitivity/specificity
            sensitivity = recall # same as macro recall
            specificity = 0 # complex for multi-class, usually just set to 0 or average
            for i in range(len(self.categories)):
                temp_tn = np.sum(conf_matrix) - (np.sum(conf_matrix[i, :]) + np.sum(conf_matrix[:, i]) - conf_matrix[i, i])
                temp_fp = np.sum(conf_matrix[:, i]) - conf_matrix[i, i]
                specificity += (temp_tn / (temp_tn + temp_fp)) if (temp_tn + temp_fp) > 0 else 0
            specificity = (specificity / len(self.categories)) * 100

        auc = 0
        if y_scores is not None:
            try:
                if len(self.categories) > 2:
                    auc = roc_auc_score(y_true, y_scores, multi_class='ovr', average='macro') * 100
                else:
                    auc = roc_auc_score(y_true, y_scores) * 100
            except:
                auc = 0

        new_row = {
            'Algorithm': algo_name,
            'Accuracy': accuracy,
            'Precision': precision,
            'Recall': recall,
            'F1-Score': f1,
            'Sensitivity': sensitivity,
            'Specificity': specificity,
            'AUC': auc
        }
        self.metrics_df = pd.concat([self.metrics_df, pd.DataFrame([new_row])], ignore_index=True)
        
        # Per class performance
        cr = classification_report(y_true, y_pred, target_names=self.categories, output_dict=True, zero_division=0)
        self.class_performance_dfs[algo_name] = pd.DataFrame(cr).transpose()

        if self.text_widget:
            self.text_widget.insert(tk.END, f"\n{algo_name} Evaluation:\n")
            self.text_widget.insert(tk.END, f"Accuracy: {accuracy:.2f}%\n")
            self.text_widget.insert(tk.END, f"Precision: {precision:.2f}%\n")
            self.text_widget.insert(tk.END, f"Recall: {recall:.2f}%\n")
            self.text_widget.insert(tk.END, f"F1-Score: {f1:.2f}%\n")
            self.text_widget.insert(tk.END, "-----------------------------------\n")
            self.text_widget.see(tk.END)

        return accuracy, precision, recall, f1
