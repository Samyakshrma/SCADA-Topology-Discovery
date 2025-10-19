
import pandas as pd
from sklearn.preprocessing import LabelEncoder
from sklearn.impute import SimpleImputer
import joblib
from pydantic import BaseModel

file_path = 'MOCK_DATA.csv'  # Path to your dataset
data = pd.read_csv(file_path)

# Preprocessing steps
imputer = SimpleImputer(strategy='mean')
data[['Inbound Octets', 'Outbound Octets', 'Inbound Errors', 'Outbound Errors']] = imputer.fit_transform(data[['Inbound Octets', 'Outbound Octets', 'Inbound Errors', 'Outbound Errors']])

le_admin_status = LabelEncoder()
le_oper_status = LabelEncoder()

data['Admin Status'] = le_admin_status.fit_transform(data['Admin Status'])
data['Oper Status'] = le_oper_status.fit_transform(data['Oper Status'])
data['Inbound Error Rate'] = data['Inbound Errors'] / (data['Inbound Octets'] + 1)
data['Outbound Error Rate'] = data['Outbound Errors'] / (data['Outbound Octets'] + 1)
data['Traffic Rate'] = (data['Inbound Octets'] + data['Outbound Octets']) / 2


class PredictionRequest(BaseModel):
    inbound_octets: float
    outbound_octets: float
    inbound_errors: float
    outbound_errors: float
    admin_status: str
    oper_status: str


def predict_failure(request):
    """
    Predict the failure based on the input data and return both failure and non-failure probabilities.
    """
    # Preprocess the input data
    input_data = {
        'Inbound Octets': [request["inbound_octets"]],
        'Outbound Octets': [request["outbound_octets"]],
        'Inbound Errors': [request["inbound_errors"]],
        'Outbound Errors': [request["outbound_errors"]],
        'Admin Status': [request["admin_status"]],
        'Oper Status': [request["oper_status"]],
    }

    input_df = pd.DataFrame(input_data)
    # imputer = SimpleImputer(strategy='mean')
    # le_admin_status = LabelEncoder()
    # le_oper_status = LabelEncoder()
    model_file = "failure_model.pkl"

    # Preprocessing the data similar to training phase
    input_df[['Inbound Octets', 'Outbound Octets', 'Inbound Errors', 'Outbound Errors']] = imputer.transform(input_df[['Inbound Octets', 'Outbound Octets', 'Inbound Errors', 'Outbound Errors']])
    input_df['Admin Status'] = le_admin_status.transform(input_df['Admin Status'])
    input_df['Oper Status'] = le_oper_status.transform(input_df['Oper Status'])
    input_df['Inbound Error Rate'] = input_df['Inbound Errors'] / (input_df['Inbound Octets'] + 1)
    input_df['Outbound Error Rate'] = input_df['Outbound Errors'] / (input_df['Outbound Octets'] + 1)
    input_df['Traffic Rate'] = (input_df['Inbound Octets'] + input_df['Outbound Octets']) / 2

    # Selecting features for prediction
    features = ['Inbound Octets', 'Outbound Octets', 'Inbound Errors', 'Outbound Errors', 'Inbound Error Rate', 'Outbound Error Rate', 'Traffic Rate', 'Admin Status']
    input_data_preprocessed = input_df[features]

    # Load the model and make predictions
    model = joblib.load(model_file)
    
    # Get both the predicted class and probabilities for failure and non-failure
    probabilities = model.predict_proba(input_data_preprocessed)
    predicted_class = model.predict(input_data_preprocessed)

    # Extract the failure and non-failure probabilities
    failure_probability = probabilities[0][1]  # Probability of failure (class 1)
    non_failure_probability = probabilities[0][0]  # Probability of non-failure (class 0)

    # Return the prediction and probabilities
    return {
        "predicted_failure": int(predicted_class[0]),
        "failure_probability": failure_probability,
        "non_failure_probability": non_failure_probability
    }
