import os
import joblib
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import SGDClassifier

MODEL_FILE = 'ml_model.pkl'

class ComplaintPriorityPredictor:
    def __init__(self):
        self.vectorizer = None
        self.classifier = None
        self._load_or_train()

    def _train_initial_model(self):
        # Synthetic dataset for initial training
        data = [
            ("The fan in my room is making noise", "Low"),
            ("Hostel food is not good today", "Low"),
            ("Water cooler is empty on the 3rd floor", "Low"),
            ("Wifi is slow in the library", "Medium"),
            ("My grade is updated incorrectly on the portal", "Medium"),
            ("Leaking roof in hostel room 201", "Medium"),
            ("Fire alarm going off in the main building", "High"),
            ("No electricity in the entire campus", "High"),
            ("Medical emergency in the sports ground", "High"),
            ("Water pipes bursted in cafeteria", "High"),
            ("Server down, cannot submit assignment due in 1 hour", "High"),
            ("Library closed during operating hours", "Medium"),
            ("Need a new chair for my desk", "Low")
        ]
        X_train_texts = [item[0] for item in data]
        y_train = [item[1] for item in data]

        self.vectorizer = CountVectorizer(stop_words='english')
        X_train_features = self.vectorizer.fit_transform(X_train_texts)

        self.classifier = SGDClassifier(loss='log_loss', max_iter=1000, tol=1e-3, random_state=42)
        self.classifier.fit(X_train_features, y_train)

        # Save model
        joblib.dump((self.vectorizer, self.classifier), MODEL_FILE)
        print("Trained and saved new initial ML model.")

    def _load_or_train(self):
        if os.path.exists(MODEL_FILE):
            try:
                self.vectorizer, self.classifier = joblib.load(MODEL_FILE)
                print("Loaded existing ML model.")
            except Exception as e:
                print(f"Error loading model: {e}. Retraining...")
                self._train_initial_model()
        else:
            self._train_initial_model()

    def predict_priority(self, title, description):
        text = f"{title} {description}"
        if not self.vectorizer or not self.classifier:
            return "Medium" # Fallback
        
        try:
            features = self.vectorizer.transform([text])
            prediction = self.classifier.predict(features)[0]
            return prediction
        except Exception as e:
            print(f"Prediction error: {e}")
            return "Medium"

# Singleton instance
classifier_service = ComplaintPriorityPredictor()

def get_priority(title, description):
    return classifier_service.predict_priority(title, description)
