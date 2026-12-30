import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
import pickle

# 🔥 DIRECT LOAD (same folder)
data = pd.read_excel("emotion_dataset_6_emotions.xlsx")

print("Dataset Loaded!")

# FEATURES
X = data[['hr','gsr','temp','motion']]
y = data['emotion']

# SPLIT
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

# MODEL
model = RandomForestClassifier(n_estimators=100)
model.fit(X_train, y_train)

print("Model Trained!")

# ACCURACY
y_pred = model.predict(X_test)
accuracy = accuracy_score(y_test, y_pred)

print("Accuracy:", accuracy)

# SAVE MODEL
pickle.dump(model, open("emotion_model.pkl", "wb"))

print("Model Saved!")

# TEST
sample = [[80,1500,36.5,20000]]
prediction = model.predict(sample)

print("Sample Prediction:", prediction[0])