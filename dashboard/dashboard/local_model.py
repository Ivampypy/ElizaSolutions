"""Load the fitted project CatBoost hurdle artifacts without retraining.

Implements notebooks/03_modeling_and_uplift.ipynb: purchase probability times
nonnegative conditional-positive spending. No generated forecasts or fallback
models are used. Numeric missing values remain NaN for CatBoost's native bins.
"""
from __future__ import annotations

import hashlib
import json
import os
import math
from pathlib import Path

from pydantic import ValidationError

try:
    from .contracts import ModelRequest, ServiceError, TrainingEvidence
except ImportError:
    from contracts import ModelRequest, ServiceError, TrainingEvidence


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class LocalCatBoostPredictor:
    """Read-only fitted-model adapter with auditable feature and training inputs."""

    def __init__(self, project_root: str | Path):
        self.project_root = Path(project_root).resolve()
        self.artifacts_dir = self.project_root / 'models_artifacts'
        self.prepared_dir = self.project_root / 'prepared_data'
        try:
            import numpy as np
            import pandas as pd
            from catboost import CatBoostClassifier, CatBoostRegressor, Pool, CatBoostError
        except ImportError as error:
            raise ServiceError('Install dashboard/requirements.txt for local CatBoost scoring', 503) from error
        self._np, self._pd, self._Pool, self._CatBoostError = np, pd, Pool, CatBoostError
        self._batch_size = 8192
        try:
            metadata_path = self.prepared_dir/'feature_metadata.json'
            training_path = self.prepared_dir/'training_data.csv'
            self.metadata = json.loads(metadata_path.read_text())
            self.feature_columns = self.metadata['model_feature_columns']
            self.categorical_columns = self.metadata['categorical_feature_names']
            self.target_column = self.metadata['primary_target_column']
            training_hash = file_hash(training_path)
            if training_hash != self.metadata['datasets']['training_data']['csv_sha256']:
                raise ValueError('Prepared training source fingerprint mismatch')
            source = pd.read_csv(training_path, usecols=['user_id','month_index','data_split'])
            self.split_ids, self.split_summary = {}, []
            roles = {'train':('fit',True,True),'validation':('early_stopping',False,True),'test':('evaluation',False,False)}
            for split,(role,used_fit,used_selection) in roles.items():
                subset = source.loc[source.data_split.eq(split)]
                months = sorted(int(m) for m in subset.month_index.unique())
                if months != self.metadata['periods'][split]['months'] or subset.empty:
                    raise ValueError('Temporal split differs from colleague preparation metadata')
                self.split_ids[split] = set(int(uid) for uid in subset.user_id.unique())
                self.split_summary.append({'name':split,'role':role,'rows':len(subset),'customers':len(self.split_ids[split]),
                    'month_indices':months,'months':[f'{2024+(m-1)//12}-{(m-1)%12+1:02d}' for m in months],
                    'used_for_fitting':used_fit,'used_for_model_selection':used_selection})
            self.trained_ids = self.split_ids['train']
            self.early_stopping_ids = self.split_ids['validation']
            self.unseen_ids = set(source.user_id.unique()) - self.trained_ids - self.early_stopping_ids
            self.classifier, self.regressor = CatBoostClassifier(), CatBoostRegressor()
            self.classifier.load_model(str(self.artifacts_dir/'catboost_hurdle_clf.cbm'))
            self.regressor.load_model(str(self.artifacts_dir/'catboost_hurdle_reg.cbm'))
            expected_cat = [self.feature_columns.index(c) for c in self.categorical_columns]
            for model in [self.classifier,self.regressor]:
                if model.feature_names_ != self.feature_columns or model.get_cat_feature_indices() != expected_cat:
                    raise ValueError('Original fitted model feature schema mismatch')
            if list(self.classifier.classes_) != [0,1]:raise ValueError('Invalid classifier classes')
            self.artifact_hashes={name:file_hash(self.artifacts_dir/name) for name in ['catboost_hurdle_clf.cbm','catboost_hurdle_reg.cbm']}
            identity={**self.artifact_hashes,'feature_metadata.json':file_hash(metadata_path)}
            self.model_version='catboost-hurdle-'+hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()[:16]
            self.feature_cutoff_month=21
            self.inference_calendar=['2025-10','2025-11','2025-12']
            self.training_membership=TrainingEvidence(
                source='prepared_data/training_data.csv, data_split=train; original notebook 03 temporal split',
                source_sha256=training_hash, notebook='notebooks/03_modeling_and_uplift.ipynb',
                notebook_sha256=file_hash(self.project_root/'notebooks/03_modeling_and_uplift.ipynb'),
                training_rows=int(source.data_split.eq('train').sum()),training_customers=len(self.trained_ids),
                training_months=self.metadata['periods']['train']['months'],
                early_stopping_customers=len(self.early_stopping_ids),heldout_customers=len(self.unseen_ids),
                evidence='Original colleague model: fitting on Jan–May, early stopping on Jun–Jul, final evaluation on untouched Aug–Sep rows. Temporal test rows are held out; customer identities can repeat.'
            ).model_dump(mode='json')
            comparison=pd.read_csv(self.artifacts_dir/'model_comparison_test.csv')
            selected=comparison.loc[comparison.Model.eq('CatBoost (Two-Stage Hurdle)')]
            if len(selected)!=1:raise ValueError('Original hurdle evaluation is missing or ambiguous')
            mapping={'test_mae_rub':'Test_MAE_RUB','test_rmse_rub':'Test_RMSE_RUB','actual_mean_rub':'Actual_Mean_RUB','predicted_mean_rub':'Pred_Mean_RUB','calibration_ratio':'Calibration_Ratio'}
            self.metrics=[]
            for name,column in mapping.items():
                value=float(selected.iloc[0][column])
                if not math.isfinite(value) or value<0:raise ValueError('Invalid original evaluation metric')
                self.metrics.append({'name':name,'value':value,'dataset':'test: 2025-08 to 2025-09','notes':'Original colleague temporal split; test labels do not participate in fitting or early stopping.'})
        except (OSError,ValueError,KeyError,TypeError,RuntimeError,CatBoostError) as error:
            raise ServiceError('Original colleague model artifacts or temporal split are missing or inconsistent',503) from error
        self.artifact_provenance={'provider':'local_catboost_hurdle','model_version':self.model_version,
            'artifacts':{'models_artifacts/'+k:v for k,v in self.artifact_hashes.items()},
            'formula':'P(purchase) * max(conditional_positive_spend, 0)',
            'classifier_trees':int(self.classifier.tree_count_),'regressor_trees':int(self.regressor.tree_count_),
            'target':self.target_column,'training_membership':self.training_membership,
            'feature_cutoff_month':21,'inference_calendar':self.inference_calendar}
        self.notes=[
            'Uses the original colleague CatBoost model and the data_split column from notebook 03, without customer resplitting.',
            'Train: January–May 2025, 168850 rows. Validation: June–July, 67540 rows, early stopping only. Test: August–September, 67540 rows, final evaluation only.',
            'The test cohort contains held-out observations of source customers. It is a temporal holdout, not a claim of unseen customer identities.',
            'Allowed rates are scored by the original model; the optimizer may select low rates. No fixed 2% rule is applied.']

    def predict(self, rows: list[dict]) -> list[dict]:
        if not isinstance(rows, list) or not rows:
            raise ServiceError("Local model scoring requires a nonempty candidate list", 503)
        output, seen = [], set()
        try:
            for start in range(0, len(rows), self._batch_size):
                request = ModelRequest(model_version=self.model_version, rows=rows[start:start + self._batch_size])
                batch = [candidate.model_dump(mode="python") for candidate in request.rows]
                feature_rows = []
                for candidate in batch:
                    key = tuple(candidate[c] for c in ("user_id", "month_index", "category_id", "rate_pct"))
                    if key in seen:
                        raise ServiceError("Local model candidate keys must be unique", 503)
                    seen.add(key)
                    if not set(self.feature_columns).issubset(candidate):
                        raise ServiceError("Candidate data is missing declared model features", 503)
                    values = {}
                    for column in self.feature_columns:
                        value = candidate[column]
                        if column in self.categorical_columns:
                            if not isinstance(value, str) or not value:
                                raise ServiceError("Categorical model inputs must be nonempty source strings", 503)
                        elif value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)):
                            raise ServiceError("Numerical model inputs must be finite numbers or null", 503)
                        values[column] = value
                    feature_rows.append(values)
                frame = self._pd.DataFrame(feature_rows, columns=self.feature_columns)
                for column in self.categorical_columns:
                    frame[column] = frame[column].astype(str)
                for column in set(self.feature_columns) - set(self.categorical_columns):
                    frame[column] = self._pd.to_numeric(frame[column], errors="raise").astype(float)
                pool = self._Pool(frame, cat_features=self.categorical_columns)
                probabilities = self.classifier.predict_proba(pool, thread_count=2)[:, 1]
                amounts = self.regressor.predict(pool, thread_count=2)
                if (not self._np.isfinite(probabilities).all() or not self._np.isfinite(amounts).all()
                        or (probabilities < 0).any() or (probabilities > 1).any()):
                    raise ServiceError("Fitted model produced invalid spending components", 503)
                predictions = probabilities * self._np.clip(amounts, 0, None)
                if not self._np.isfinite(predictions).all():
                    raise ServiceError("Fitted model produced non-finite expected spending", 503)
                for candidate, prediction in zip(batch, predictions):
                    output.append({**{key: candidate[key] for key in ("user_id", "month_index", "category_id", "rate_pct")},
                                   "expected_spend_rub": float(prediction)})
        except ServiceError:
            raise
        except (ValidationError, ValueError, TypeError, KeyError, RuntimeError, self._CatBoostError) as error:
            raise ServiceError("Local CatBoost prediction failed; no generated-data fallback is available", 503) from error
        return output
