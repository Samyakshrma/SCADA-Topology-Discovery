from pydantic import BaseModel
import pickle
import numpy as np
import pandas as pd
with open('router_failure_model.pkl', 'rb') as model_file:
    model = pickle.load(model_file)

with open('tfidf_vector.pkl', 'rb') as vectorizer_file:
    vectorizer = pickle.load(vectorizer_file)

with open('label_encoder.pkl', 'rb') as encoder_file:
    loaded_encoder = pickle.load(encoder_file)


class SyslogMessage(BaseModel):
    event: str
    message: str
    ip: str
    severity: int
    recv_date: str

class PredictBody(BaseModel):
    data: list[SyslogMessage]

def predict(syslog_message):
    new_data_df = pd.DataFrame(syslog_message, columns=['event', 'message', 'ip', 'severity', 'recv_date'])
    new_data_df['recv_date'] = pd.to_datetime(new_data_df['recv_date'])
    new_data_df['hour'] = new_data_df['recv_date'].dt.hour
    new_data_df['day_of_week'] = new_data_df['recv_date'].dt.dayofweek
    new_data_df['is_night'] = new_data_df['hour'].apply(lambda x: 1 if x < 6 else 0)
    new_data_df['ip_prefix'] = new_data_df['ip'].apply(lambda x: x.split('.')[0])
    new_data_df['ip_encoded'] = loaded_encoder.transform(new_data_df['ip_prefix'])

    new_data_df['text'] = new_data_df['event'] + ' ' + new_data_df['message']
    new_data_text = vectorizer.transform(new_data_df['text']).toarray()
    new_data_features = np.hstack((new_data_text, new_data_df[['severity', 'hour', 'day_of_week', 'is_night', 'ip_encoded']].values))
    
    probabilities = model.predict_proba(new_data_features)
    return {
        "prediction": np.argmax(probabilities[0]).item(),
        "failure_probability": probabilities[0][0],
        "non_failure_probability": probabilities[0][1]
    }
