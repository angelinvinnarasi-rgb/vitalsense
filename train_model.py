import pandas as pd
from xgboost import XGBClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
import pickle

# ==========================
# LOAD DATASET
# ==========================
data = pd.read_csv("hemodialysis_data.csv")

# ==========================
# CLEAN COLUMN NAMES
# ==========================
data.columns = (
    data.columns
    .str.strip()
    .str.lower()
    .str.replace(" ", "_")
    .str.replace(r"[()\/]", "", regex=True)
)

# ==========================
# REMOVE DUPLICATE COLUMNS (IMPORTANT FIX)
# ==========================
data = data.loc[:, ~data.columns.duplicated()]

# ==========================
# HANDLE BOOLEAN VALUES
# ==========================
data['diabetes'] = data['diabetes'].astype(str).str.upper().map({'TRUE': 1, 'FALSE': 0})
data['hypertension'] = data['hypertension'].astype(str).str.upper().map({'TRUE': 1, 'FALSE': 0})

data['diabetes'].fillna(0, inplace=True)
data['hypertension'].fillna(0, inplace=True)

# ==========================
# ENCODE CATEGORICAL COLUMNS
# ==========================
categorical_cols = [
    'gender',
    'kidney_failure_cause',
    'dialysate_composition',
    'vascular_access_type',
    'dialyzer_type'
]

encoders = {}

for col in categorical_cols:
    le = LabelEncoder()
    data[col] = data[col].astype(str)
    data[col] = le.fit_transform(data[col])
    encoders[col] = le

# ==========================
# TARGET VARIABLE
# ==========================
target = 'disease_severity'

le_target = LabelEncoder()
data[target] = le_target.fit_transform(data[target])

# ==========================
# FEATURES & TARGET
# ==========================
X = data.drop(columns=[target])
y = data[target]

# ==========================
# TRAIN TEST SPLIT
# ==========================
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

# ==========================
# TRAIN MODEL
# ==========================
model = XGBClassifier(
    n_estimators=200,
    max_depth=6,
    learning_rate=0.08,
    use_label_encoder=False,
    eval_metric='mlogloss'
)

model.fit(X_train, y_train)

# ==========================
# EVALUATE
# ==========================
y_pred = model.predict(X_test)
accuracy = accuracy_score(y_test, y_pred)

print("✅ Model Accuracy:", round(accuracy * 100, 2), "%")

# ==========================
# CLASS LABEL CHECK (VERY IMPORTANT)
# ==========================
print("📊 Classes:", list(le_target.classes_))

# ==========================
# SAVE MODEL
# ==========================
pickle.dump(model, open("dialysis_model.pkl", "wb"))
pickle.dump(le_target, open("label_encoder.pkl", "wb"))
pickle.dump(encoders, open("encoders.pkl", "wb"))

print("✅ Model trained and saved successfully!")