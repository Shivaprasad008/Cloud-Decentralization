from tkinter import messagebox
from tkinter import *
from tkinter import simpledialog
import tkinter
from tkinter import ttk
from tkinter import filedialog
from tkinter import END  
import pandas as pd
import numpy as np
import seaborn as sns
import matplotlib.pyplot as plt
import os
import cv2
import pickle
import joblib
from scipy.stats import mode
from sklearn.preprocessing import label_binarize
from keras.preprocessing import image

from sklearn.metrics import roc_curve
from sklearn.metrics import accuracy_score, classification_report, roc_auc_score, roc_curve

from sklearn.metrics import confusion_matrix, precision_score, recall_score, f1_score

from keras.layers import Convolution2D,MaxPooling2D,Conv2D,Flatten, Dense, Dropout, BatchNormalization
from tensorflow.keras.models import model_from_json

from keras.models import Sequential
from tensorflow.keras.preprocessing.image import ImageDataGenerator

from sklearn.preprocessing import normalize, LabelEncoder,StandardScaler
from sklearn.neighbors import KNeighborsClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.ensemble import  ExtraTreesClassifier, VotingClassifier,RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.svm import SVC
from tensorflow.keras.applications import DenseNet121
from tensorflow.keras.applications.densenet import preprocess_input
from skimage.transform import resize
from skimage.io import imread
from skimage import io, transform
from tensorflow.keras.applications import Xception
from tensorflow.keras.applications.xception import preprocess_input

from metrics_calculator import MetricsCalculator
from graphs import GraphPlotter

main = Tk()
main.geometry("1300x1200")

global filename
global X, Y
global model
global accuracy
global accuracy, precision, recall, f1

# Initialize empty lists for features and labelsz
X = []
Y = []

base_model = DenseNet121(weights='imagenet', include_top=False, pooling='avg')
model_folder = "model"

def uploadDataset():
    global filename,categories,metrics_calculator
    text.delete('1.0', END)
    filename = filedialog.askdirectory(initialdir=".")
    categories = [d for d in os.listdir(filename) if os.path.isdir(os.path.join(filename, d))]
    text.insert(END,'Dataset loaded\n')
    text.insert(END,"Classes found in dataset: "+str(categories)+"\n")
    metrics_calculator = MetricsCalculator(categories,text_widget=text) # Assign Labels to Performance Evaluation  


def DenseNet121_feature_extraction():
    global X, Y, base_model,categories,filename
    text.delete('1.0', END)

    model_data_path = "model/X.npy"
    model_label_path_GI = "model/Y.npy"

    if os.path.exists(model_data_path) and os.path.exists(model_label_path_GI):
        X = np.load(model_data_path)
        Y = np.load(model_label_path_GI)
    else:
 
        X = []
        Y = []
        data_folder=filename
        for class_label, class_name in enumerate(categories):
            class_folder = os.path.join(data_folder, class_name)
            for img_file in os.listdir(class_folder):
                if img_file.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.gif')):
                    img_path = os.path.join(class_folder, img_file)
                    print(img_path)
                    img = image.load_img(img_path, target_size=(128,128))
                    x = image.img_to_array(img)
                    x = np.expand_dims(x, axis=0)
                    x = preprocess_input(x)
                    features = base_model.predict(x)
                    features = np.squeeze(features)  # Flatten the features
                    X.append(features)
                    Y.append(class_label)
        # Convert lists to NumPy arrays
        X = np.array(X)
        Y = np.array(Y)

        # Save processed images and labels
        np.save(model_data_path, X)
        np.save(model_label_path_GI, Y)
            
    text.insert(END, "Image Preprocessing Completed\n")
    text.insert(END, "Xception Feature Extraction completed\n")
    text.insert(END, f"Feature Dimension: {X.shape}\n")


  
def Train_test_spliting():
    global X, Y, X_train, X_test, y_train, y_test
    text.delete('1.0', END)
    
    
    X_downsampled = X
    Y_downsampled = Y
    indices_file = os.path.join(model_folder, "shuffled_indices.npy")  
    if os.path.exists(indices_file):
        indices = np.load(indices_file)
        X_downsampled = X_downsampled[indices]
        Y_downsampled = Y_downsampled[indices]  
    else:
        indices = np.arange(X_downsampled.shape[0])
        np.random.shuffle(indices)
        np.save(indices_file, indices)
        X_downsampled = X_downsampled[indices]
        Y_downsampled = Y_downsampled[indices]
        
    
    X_train, X_test, y_train, y_test = train_test_split(X_downsampled, Y_downsampled, test_size=0.2, random_state=42)

    text.insert(END, f"Input Data Train  Size: {X_train.shape}\n")
    text.insert(END, f"Input Data Test  Size: {X_test.shape}\n")
    text.insert(END, f"Output  Train Size: {y_train.shape}\n")
    text.insert(END, f"Output  Test Size: {y_test.shape}\n")

    



def performance_evaluation(label,algorithm, predict, y_test):
    global categories

    a = accuracy_score(y_test,predict)*100
    p = precision_score(y_test, predict,average='macro') * 100
    r = recall_score(y_test, predict,average='macro') * 100
    f = f1_score(y_test, predict,average='macro') * 100

    text.insert(END,algorithm+" Accuracy  :  "+str(a)+"\n")
    text.insert(END,algorithm+" Precision : "+str(p)+"\n")
    text.insert(END,algorithm+" Recall    : "+str(r)+"\n")
    text.insert(END,algorithm+" FScore    : "+str(f)+"\n")
    conf_matrix = confusion_matrix(y_test, predict)
    total = sum(sum(conf_matrix))
    se = conf_matrix[0,0]/(conf_matrix[0,0]+conf_matrix[0,1])
    se = se* 100
    text.insert(END,algorithm+' Sensitivity : '+str(se)+"\n")
    sp = conf_matrix[1,1]/(conf_matrix[1,0]+conf_matrix[1,1])
    sp = sp* 100
    text.insert(END,algorithm+' Specificity : '+str(sp)+"\n\n")
    
    CR = classification_report(y_test, predict,target_names=categories)
    text.insert(END,algorithm+' Classification Report \n')
    text.insert(END,algorithm+ str(CR) +"\n\n")

    # ROC and AUC
    if len(categories) > 2:
        # Multi-class ROC-AUC using One-vs-Rest
        y_test_bin = label_binarize(y_test, classes=range(len(categories)))
        predict_bin = label_binarize(predict, classes=range(len(categories)))

        auc_score = roc_auc_score(y_test_bin, predict_bin, average="macro", multi_class="ovr")
        text.insert(END, algorithm + ' AUC Score (Macro Avg) : ' + str(auc_score * 100) + "\n\n")

        # Plot ROC for each class
        plt.figure(figsize=(8, 6))
        for i in range(len(categories)):
            fpr, tpr, _ = roc_curve(y_test_bin[:, i], predict_bin[:, i])
            plt.plot(fpr, tpr, label=f"Class {categories[i]}")

        plt.plot([0, 1], [0, 1], 'k--')
        plt.xlabel('False Positive Rate')
        plt.ylabel('True Positive Rate')
        plt.title(algorithm + " ROC Curve (Multi-class)")
        plt.legend()
        plt.show()

    else:
        # Binary AUC
        auc_score = roc_auc_score(y_test, predict)
        text.insert(END, algorithm + ' AUC Score : ' + str(auc_score * 100) + "\n\n")

        fpr, tpr, _ = roc_curve(y_test, predict)
        plt.figure()
        plt.plot(fpr, tpr, color='darkorange', lw=2, label='ROC curve (area = %0.2f)' % auc_score)
        plt.plot([0, 1], [0, 1], color='navy', lw=2, linestyle='--')
        plt.xlabel('False Positive Rate')
        plt.ylabel('True Positive Rate')
        plt.title(algorithm + " ROC Curve")
        plt.legend(loc="lower right")
        plt.show()
    
    plt.figure(figsize =(6, 6)) 
    ax = sns.heatmap(conf_matrix, xticklabels = categories, yticklabels = categories, annot = True, cmap="cubehelix" ,fmt ="g");
    ax.set_ylim([0,len(categories)])
    plt.title(algorithm+" Confusion matrix") 
    plt.ylabel('True class') 
    plt.xlabel('Predicted class') 
    plt.show()       

    # ROC and AUC
    if len(categories) > 2:
        # Multi-class ROC-AUC using One-vs-Rest
        y_test_bin = label_binarize(y_test, classes=range(len(categories)))
        predict_bin = label_binarize(predict, classes=range(len(categories)))

        auc_score = roc_auc_score(y_test_bin, predict_bin, average="macro", multi_class="ovr")
        text.insert(END, algorithm + ' AUC Score (Macro Avg) : ' + str(auc_score * 100) + "\n\n")

        # Plot ROC for each class
        plt.figure(figsize=(8, 6))
        for i in range(len(categories)):
            fpr, tpr, _ = roc_curve(y_test_bin[:, i], predict_bin[:, i])
            plt.plot(fpr, tpr, label=f"Class {categories[i]}")

        plt.plot([0, 1], [0, 1], 'k--')
        plt.xlabel('False Positive Rate')
        plt.ylabel('True Positive Rate')
        plt.title(algorithm + " ROC Curve (Multi-class)")
        plt.legend()
        plt.show()

    else:
        # Binary AUC
        auc_score = roc_auc_score(y_test, predict)
        text.insert(END, algorithm + ' AUC Score : ' + str(auc_score * 100) + "\n\n")

        fpr, tpr, _ = roc_curve(y_test, predict)
        plt.figure()
        plt.plot(fpr, tpr, color='darkorange', lw=2, label='ROC curve (area = %0.2f)' % auc_score)
        plt.plot([0, 1], [0, 1], color='navy', lw=2, linestyle='--')
        plt.xlabel('False Positive Rate')
        plt.ylabel('True Positive Rate')
        plt.title(algorithm + " ROC Curve")
        plt.legend(loc="lower right")
        plt.show()
    return (a, p, r, f)



from sklearn.linear_model import Perceptron

def Model_Perceptron():
    global X_train, X_test, y_train, y_test, Model1,metrics_calculator
    text.delete('1.0', END)
    model_filename = os.path.join(model_folder, "Perceptron_model.pkl")
    
    if os.path.exists(model_filename):
        Model1 = joblib.load(model_filename)
    else:
        Model1 = Perceptron(
        max_iter=1,         # Very low number of iterations
        eta0=0.0001,        # Extremely small learning rate
        random_state=42,
        tol=None,           # Disables early stopping
        shuffle=False  )
        Model1.fit(X_train, y_train)
        joblib.dump(Model1, model_filename,compress=5)
    
    Y_pred   = Model1.predict(X_test)
    y_scores = Model1.decision_function(X_test)

    #performance_evaluation(categories, "Perceptron Model", y_test, Y_pred)
    metrics_calculator.calculate_metrics('Existing Perceptron', Y_pred, y_test, y_scores)



from sklearn.neighbors import NearestCentroid
from sklearn.metrics import pairwise_distances

def Model_NearestCentroid():
    global X_train, X_test, y_train, y_test, Model1,metrics_calculator
    text.delete('1.0', END)
    
    model_filename = os.path.join(model_folder, "NearestCentroid_model.pkl")
    
    if os.path.exists(model_filename):
        Model1 = joblib.load(model_filename)
    else:
        Model1 = NearestCentroid()
        Model1.fit(X_train, y_train)
        joblib.dump(Model1, model_filename)
    
    Y_pred = Model1.predict(X_test)
    #y_scores = Model1.decision_function(X_test)
    distances = pairwise_distances(X_test, Model1.centroids_)
    y_scores = -distances[np.arange(len(X_test)), Y_pred]
    #performance_evaluation(categories, "Existing NearestCentroid", y_test, Y_pred)
    metrics_calculator.calculate_metrics('Existing Nearest Centroid', Y_pred, y_test, y_scores)


from sklearn.ensemble import VotingClassifier
from sklearn.neighbors import KNeighborsClassifier, RadiusNeighborsClassifier

def Model_KNN_Radius_Combined():
    global X_train, X_test, y_train, y_test, Model1
    text.delete('1.0', END)

    model_filename = os.path.join(model_folder, "KNN_RadiusCombined_model.pkl")

    if os.path.exists(model_filename):
        Model1 = joblib.load(model_filename)
    else:
        knn = KNeighborsClassifier(n_neighbors=5)
        radius = RadiusNeighborsClassifier(radius=1.0, outlier_label='most_frequent')

        Model1 = VotingClassifier(estimators=[
            ('knn', knn),
            ('radius', radius)
        ], voting='hard')

        Model1.fit(X_train, y_train)
        joblib.dump(Model1, model_filename)

    Y_pred = Model1.predict(X_test)
    performance_evaluation(categories, "Combined KNN & RadiusNeighborsClassifier", y_test, Y_pred)


from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.ensemble import ExtraTreesClassifier, VotingClassifier
from sklearn.svm import SVC

import os
import cv2
import numpy as np
import joblib
import torch
import tensorflow as tf
from sklearn.model_selection import train_test_split
from tensorflow import keras
from tensorflow.keras import layers
from transformers import ViTModel, ViTImageProcessor

# -------------------------------
# Vision Transformer Training
# -------------------------------
from transformers import ViTModel, ViTImageProcessor
from tensorflow.keras.preprocessing import image
import numpy as np
import os
import torch

def FE_ViT():
    global X, Y, categories, filename
    text.delete('1.0', END)

    model_data_path = "model/X_vit.npz"
    model_label_path = "model/Y_vit.npz"

    if os.path.exists(model_data_path) and os.path.exists(model_label_path):
        data = np.load(model_data_path)
        X = data['X']
        labels = np.load(model_label_path)
        Y = labels['Y']
        text.insert(END, "Loaded pre-extracted ViT features\n")
    else:
        X = []
        Y = []
        data_folder = filename

        # Load pretrained ViT model and processor
        model_name = "google/vit-base-patch16-224-in21k"
        processor = ViTImageProcessor.from_pretrained(model_name)
        vit_model = ViTModel.from_pretrained(model_name)

        for class_label, class_name in enumerate(categories):
            class_folder = os.path.join(data_folder, class_name)
            for img_file in os.listdir(class_folder):
                if img_file.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.gif')):
                    img_path = os.path.join(class_folder, img_file)
                    print(img_path)

                    # Load image and convert to RGB
                    img = image.load_img(img_path, target_size=(128, 128))
                    img_array = image.img_to_array(img).astype(np.float32)
                    img_array = np.expand_dims(img_array, axis=0)

                    # Preprocess image for ViT
                    inputs = processor(img_array, return_tensors="pt")
                    with torch.no_grad():
                        outputs = vit_model(**inputs)
                    features = outputs.last_hidden_state[:, 0, :].numpy()  # CLS token

                    X.append(features.squeeze())
                    Y.append(class_label)

        # Convert lists to NumPy arrays
        X = np.array(X)
        Y = np.array(Y)

        # Save compressed features
        np.savez_compressed(model_data_path, X=X)
        np.savez_compressed(model_label_path, Y=Y)

        text.insert(END, "ViT Feature Extraction completed\n")
        text.insert(END, f"Feature Dimension: {X.shape}\n")

from sklearn.model_selection import train_test_split
from sklearn.linear_model import Perceptron
import joblib
import os

def Model_Perceptron_ViT():
    global X, Y, X_train, X_test, y_train, y_test, Model1, metrics_calculator
    text.delete('1.0', END)

    # Split data into train/test
    X_train, X_test, y_train, y_test = train_test_split(X, Y, test_size=0.2, random_state=42, stratify=Y)
    
    model_filename = os.path.join(model_folder, "Perceptron_ViT_model.pkl")
    
    if os.path.exists(model_filename):
        text.insert(END, "📂 Loading saved Perceptron model...\n")
        Model1 = joblib.load(model_filename)
    else:
        text.insert(END, "⬇️ Training new Perceptron model...\n")
        Model1 = Perceptron(
            max_iter=1000,   # More reasonable iterations
            eta0=0.01,       # Small learning rate
            random_state=42,
            tol=1e-3,
            shuffle=True
        )
        Model1.fit(X_train, y_train)
        joblib.dump(Model1, model_filename, compress=5)
        text.insert(END, "✅ Model trained and saved\n")

    # Predictions
    Y_pred = Model1.predict(X_test)
    
    # If your Perceptron has decision_function
    try:
        y_scores = Model1.decision_function(X_test)
    except:
        y_scores = None

    # Evaluate metrics
    metrics_calculator.calculate_metrics('Perceptron ViT', Y_pred, y_test, y_scores)
    text.insert(END, f"Model evaluation completed.\n")



from transformers import ViTModel, ViTImageProcessor
import torch
import os

model_folder = "model"

# Load ViT model and processor once at the start
vit_model_folder = os.path.join(model_folder, "vit_model")
if os.path.exists(vit_model_folder):
    vit_model = ViTModel.from_pretrained(vit_model_folder)
    processor = ViTImageProcessor.from_pretrained(vit_model_folder)
    print("Loaded saved ViT model and processor")
else:
    model_name = "google/vit-base-patch16-224-in21k"
    vit_model = ViTModel.from_pretrained(model_name)
    processor = ViTImageProcessor.from_pretrained(model_name)
    vit_model.save_pretrained(vit_model_folder)
    processor.save_pretrained(vit_model_folder)
    print("Downloaded and saved ViT model and processor")



def predict():
    global categories, Model1, processor, vit_model,processor

    # Select image
    filename = filedialog.askopenfilename(initialdir="testImages")
    if not filename:
        return

    # Load and preprocess image
    img = image.load_img(filename, target_size=(128, 128))
    img_array = image.img_to_array(img).astype(np.float32)
    img_array = np.expand_dims(img_array, axis=0)

    # Preprocess for ViT
    inputs = processor(img_array, return_tensors="pt")
    with torch.no_grad():
        outputs = vit_model(**inputs)

    # Extract CLS token features
    features = outputs.last_hidden_state[:, 0, :].numpy()

    # Predict class using Perceptron model
    preds = Model1.predict(features)
    preds = int(preds[0]) if isinstance(preds, (list, np.ndarray)) else int(preds)
    class_label = categories[preds]

    # Display image with prediction
    img_cv = cv2.imread(filename)
    img_cv = cv2.resize(img_cv, (800, 400))
    text_to_display = f'Output Classified as: {class_label}'
    cv2.putText(img_cv, text_to_display, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    cv2.imshow(f'Output Classified as: {class_label}', img_cv)
    cv2.waitKey(0)
    cv2.destroyAllWindows()


def close():
    main.destroy()
    #text.delete('1.0', END)

def Graph_plot():
    global metrics_calculator
    text.delete('1.0', END)  # Clear previous output
    graph_plotter = GraphPlotter(metrics_calculator.metrics_df, metrics_calculator.class_performance_dfs)
    graph_plotter.plot_all()
    melted_df_new = metrics_calculator.metrics_df[['Algorithm', 'Accuracy', 'Precision', 'Recall', 'F1-Score']].copy()
    melted_df_new = melted_df_new.round(3)

    # Display in Text widget
    text.insert(END, "\nClassifier Performance Summary:\n\n")
    text.insert(END, melted_df_new.to_string(index=False)) 

import os
import joblib
import tkinter as tk
from tkinter import filedialog, Text, ttk
from PIL import Image, ImageTk

# Load Background Image
bg_image = Image.open("background.jpg")  # Change with your image file
bg_image = bg_image.resize((1380, 730), Image.LANCZOS)  # Resize to match window
bg_photo = ImageTk.PhotoImage(bg_image)

bg_label = tk.Label(main, image=bg_photo)
bg_label.place(relwidth=1, relheight=1)  # Cover entire window


font = ('times', 15, 'bold')
title = Label(main, text='Transfer Learning with Vision Transformers for Accurate Plant Disease Diagnosis in Field Images')
#title.config(bg='', fg='black')  
title.config(font=font)           
#title.config(height=3, width=120)       
title.place(x=300,y=5)

font1 = ('times', 13, 'bold')
ff = ('times', 12, 'bold')

uploadButton = Button(main, text="Upload Dataset", command=uploadDataset)
uploadButton.place(x=1000,y=100)
uploadButton.config(font=ff)

processButton = Button(main, text="DenseNet121 Feature extraction", command=DenseNet121_feature_extraction)
processButton.place(x=1000,y=150)
processButton.config(font=ff)

processButton = Button(main, text="Train Test Splitting", command=Train_test_spliting)
processButton.place(x=1000,y=200)
processButton.config(font=ff)


modelButton = Button(main, text="Existing Perceptron", command=Model_Perceptron)
modelButton.place(x=1000,y=250)
modelButton.config(font=ff)

modelButton = Button(main, text="Train NearestCentroid", command=Model_NearestCentroid)
modelButton.place(x=1000,y=300)
modelButton.config(font=ff)

modelButton = Button(main, text="Train KNN RadiusNeighbors", command=Model_KNN_Radius_Combined)
modelButton.place(x=1000,y=350)
modelButton.config(font=ff)

modelButton = Button(main, text="Train Feature extraction", command=FE_ViT)
modelButton.place(x=1000,y=400)
modelButton.config(font=ff)

modelButton = Button(main, text="Train VIT", command=Model_Perceptron_ViT)
modelButton.place(x=1000,y=450)
modelButton.config(font=ff)

predictButton = Button(main, text="Upload test image", command=predict)
predictButton.place(x=1000,y=500)
predictButton.config(font=ff)


exitButton = Button(main, text="Exit", command=Graph_plot)
exitButton.place(x=1000,y=550)
exitButton.config(font=ff)

font1 = ('times', 12, 'bold')
text=Text(main,height=22,width=80)
scroll=Scrollbar(text)
text.configure(yscrollcommand=scroll.set)
text.place(x=150,y=100)
text.config(font=font1)

main.config(bg='SkyBlue')
main.mainloop()
