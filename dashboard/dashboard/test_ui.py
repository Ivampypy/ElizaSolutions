"""Real-model bilingual dashboard interaction checks using supplied source customers."""
from pathlib import Path
import csv
import os
import sys
import tempfile
import unittest
from unittest.mock import patch
from streamlit.testing.v1 import AppTest

DIRECTORY = Path(__file__).resolve().parent
sys.path.insert(0, str(DIRECTORY))


class DashboardInteractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from client import DashboardClient
        cls.client = DashboardClient(base_url="")
        cls.customers = cls.client.customers(unseen_only=False)
        cls.source_ids = [customer["user_id"] for customer in cls.customers]
        cls.test_cohort = cls.client.customers(split="test")
        cls.ids = [customer["user_id"] for customer in cls.test_cohort]
        cls.model = cls.client.model()
        assert len(cls.ids) >= 3, "The source cohort must contain customers for UI integration checks"
        cls.first_id, cls.second_id, cls.third_id = cls.ids[:3]
        cls.zero_history_id = None
        for customer in cls.customers:
            if customer.get("organic_cold_start"):
                history = cls.client.customer(customer["user_id"])["history"]
                if not history or sum(row["spend_rub"] for row in history) == 0:
                    cls.zero_history_id = customer["user_id"]
                    break

    def setUp(self):
        self.environment = patch.dict(os.environ, {"DASHBOARD_API_URL": "", "DASHBOARD_DEV_MODE": "true"})
        self.environment.start()
        self.app = AppTest.from_file(str(DIRECTORY / "app.py"), default_timeout=60).run()
        self.assertHealthy()

    def tearDown(self):
        self.environment.stop()

    def assertHealthy(self):
        self.assertFalse(self.app.exception, [item.message for item in self.app.exception])
        self.assertFalse(self.app.error, [item.value for item in self.app.error])

    def test_real_source_cohort_and_russian_default(self):
        with (DIRECTORY.parents[1]/"data/raw/users.csv").open(encoding="utf-8-sig") as handle:
            source_ids = {int(row["user_id"]) for row in csv.DictReader(handle, delimiter=";")}
        self.assertEqual(set(self.source_ids), source_ids)
        self.assertEqual(len(self.ids), 1535)
        self.assertEqual(self.app.radio(key="customer_cohort").value, "test")
        self.assertEqual(self.app.selectbox(key="language").value, "ru")
        self.assertEqual(self.app.button(key="predict_customer").label, "Рассчитать кэшбэк")
        self.assertIn("Прогноз кэшбэка для клиента", [x.value for x in self.app.subheader])
        self.assertEqual(len(self.app.dataframe), 0)
        self.assertEqual(self.app.button(key=f"customer_choose_{self.third_id}").label, "Выбрать")
        self.assertNotIn("scenario_response", [widget.key for widget in self.app.slider])
        self.assertNotIn("Демоплан", "\n".join(x.value for x in self.app.markdown))
        self.assertTrue(self.model["metrics"])

    def test_native_customer_selector_uses_loaded_model(self):
        self.app.selectbox(key="customer_selected_id").select(self.third_id).run()
        self.app.button(key="predict_customer").click().run()
        self.assertHealthy()
        result = self.app.session_state["customer_prediction"]["result"]
        self.assertEqual(result["customer"]["user_id"], self.third_id)
        self.assertEqual(result["source"], "live")
        self.assertEqual(result["model_version"], self.model["model_version"])
        self.assertTrue(result["training_membership_verified"])
        self.assertLessEqual(len(result["offers"]), 3)

    def test_test_cohort_uses_colleague_temporal_split(self):
        self.assertEqual(self.app.radio(key="customer_cohort").value, "test")
        self.assertEqual(len(self.test_cohort), 1535)
        self.assertTrue(any("67 540" in item.value for item in self.app.caption))
        self.assertIn(self.app.selectbox(key="customer_selected_id").value, set(self.ids))
        self.assertEqual(self.client.customers(unseen_only=True), [])

    def test_language_switch_relocalizes_existing_result_without_rescoring(self):
        self.app.button(key="predict_customer").click().run()
        original = self.app.session_state["customer_prediction"]["result"]
        self.app.selectbox(key="language").select("en").run()
        self.assertHealthy()
        self.assertEqual(self.app.button(key="predict_customer").label, "Predict cashback")
        self.assertIn("Recommended cashback", [x.value for x in self.app.subheader])
        self.assertEqual(self.app.session_state["customer_prediction"]["result"], original)
        self.app.selectbox(key="language").select("ru").run()
        self.assertHealthy()
        self.assertIn("Рекомендуемый кэшбэк", [x.value for x in self.app.subheader])

    def test_table_button_preserves_preferences_without_navigation(self):
        self.app.selectbox(key="language").select("en").run()
        self.app.selectbox(key="theme").select("Indigo").run()
        self.app.selectbox(key="color_mode").select("dark").run()
        self.app.slider(key="scenario_budget").set_value(40).run()
        self.app.text_input(key="customer_search").input("Customer").run()
        self.app.button(key="predict_customer").click().run()
        query = dict(self.app.query_params)
        self.app.button(key=f"customer_choose_{self.third_id}").click().run()
        self.assertHealthy()
        self.assertEqual(self.app.selectbox(key="customer_selected_id").value, self.third_id)
        self.assertEqual(self.app.selectbox(key="language").value, "en")
        self.assertEqual(self.app.selectbox(key="theme").value, "Indigo")
        self.assertEqual(self.app.selectbox(key="color_mode").value, "dark")
        self.assertEqual(self.app.slider(key="scenario_budget").value, 40)
        self.assertEqual(self.app.text_input(key="customer_search").value, "Customer")
        self.assertEqual(dict(self.app.query_params), query)
        self.assertNotIn("Recommended cashback", [x.value for x in self.app.subheader])
        self.assertEqual(self.app.button(key=f"customer_choose_{self.third_id}").label, "Selected")

    def test_changed_budget_hides_stale_prediction(self):
        self.app.button(key="predict_customer").click().run()
        self.assertIn("Рекомендуемый кэшбэк", [x.value for x in self.app.subheader])
        self.app.slider(key="scenario_budget").set_value(50).run()
        self.assertHealthy()
        self.assertNotIn("Рекомендуемый кэшбэк", [x.value for x in self.app.subheader])

    def test_zero_budget_and_no_matches_are_safe(self):
        self.app.slider(key="scenario_budget").set_value(0).run()
        self.app.button(key="predict_customer").click().run()
        self.assertHealthy()
        result = self.app.session_state["customer_prediction"]["result"]
        self.assertLessEqual(result["summary"]["nominal_cost_rub"], .01)
        self.app.text_input(key="customer_search").input("customer-that-does-not-exist").run()
        self.assertHealthy()
        self.assertIn("По выбранным фильтрам клиентов нет.", [x.value for x in self.app.info])

    def test_actual_zero_history_customer_and_localized_search(self):
        if self.zero_history_id is None:
            self.skipTest("The supplied source has no customer with zero purchase history")
        self.app.radio(key="customer_cohort").set_value("all").run()
        self.app.text_input(key="customer_search").input(f"Клиент {self.zero_history_id}").run()
        self.assertHealthy()
        self.assertEqual(self.app.selectbox(key="customer_selected_id").value, self.zero_history_id)
        self.assertIn("В доступной истории покупок нет.", [item.value for item in self.app.info])

    def test_dark_mode_is_independent_of_brand_theme(self):
        from theme import BASE_THEME_NAMES, get_theme
        self.app.selectbox(key="color_mode").select("dark").run()
        for name in BASE_THEME_NAMES:
            self.app.selectbox(key="theme").select(name).run()
            self.assertHealthy()
            self.assertEqual(self.app.selectbox(key="color_mode").value, "dark")
            self.assertIn(get_theme(name, color_mode="dark")["bg"], "\n".join(x.value for x in self.app.markdown))
        self.app.selectbox(key="color_mode").select("light").run()
        self.assertHealthy()
        self.assertEqual(self.app.selectbox(key="theme").value, BASE_THEME_NAMES[-1])

    def test_history_is_actual_and_available_before_prediction(self):
        key=f"history_view_{self.first_id}"
        self.assertEqual(self.app.radio(key=key).value, "total")
        self.app.radio(key=key).set_value("categories").run()
        selected_key=f"history_categories_{self.first_id}"
        self.assertEqual(len(self.app.multiselect(key=selected_key).value), 3)
        self.app.multiselect(key=selected_key).set_value([]).run()
        self.assertHealthy()
        self.assertIn("Выберите до трёх категорий для сравнения истории.", [item.value for item in self.app.info])
        self.app.selectbox(key="language").select("en").run()
        self.assertHealthy()
        self.assertEqual(self.app.radio(key=key).value, "categories")
        self.app.selectbox(key="customer_selected_id").select(self.second_id).run()
        self.assertHealthy()
        self.assertEqual(self.app.radio(key=f"history_view_{self.second_id}").value, "total")

    def test_presentation_hides_development_controls(self):
        with tempfile.TemporaryDirectory() as directory:
            config=Path(directory)/"presentation.toml"
            config.write_text('dev_mode = false\ndefault_language = "ru"\ndefault_theme = "T-Bank"\ncolor_mode = "dark"\nmax_width_px = 1800\n')
            with patch.dict(os.environ, {"DASHBOARD_CONFIG_PATH":str(config),"DASHBOARD_DEV_MODE":"false"}):
                app=AppTest.from_file(str(DIRECTORY/"app.py"),default_timeout=60).run()
                self.assertFalse(app.exception)
                self.assertFalse(app.error)
                self.assertNotIn("theme",[widget.key for widget in app.selectbox])
                self.assertNotIn("color_mode",[widget.key for widget in app.selectbox])
                self.assertNotIn("scenario_budget",[widget.key for widget in app.slider])
                self.assertEqual(len(app.tabs),4)
                self.assertIn("Обученная модель", "\n".join(x.value for x in app.markdown))
                self.assertIn("max-width: 1800px", "\n".join(x.value for x in app.markdown))


class CustomerHistoryPreparationTests(unittest.TestCase):
    def test_monthly_and_category_totals_preserve_supplied_history(self):
        from history_view import history_summary, category_history
        rows = [
            {"month":"2025-01","category_id":1,"category_name":"A","spend_rub":20},
            {"month":"2025-01","category_id":2,"category_name":"B","spend_rub":5},
            {"month":"2025-03","category_id":1,"category_name":"A","spend_rub":7},
        ]
        monthly, categories = history_summary(rows)
        self.assertEqual(monthly.to_dict(orient="records"), [{"month":"2025-01","spend_rub":25},{"month":"2025-03","spend_rub":7}])
        self.assertEqual(list(categories["category_id"]), [1,2])
        self.assertEqual(list(categories["spend_rub"]), [27,5])
        selected = category_history(rows, [2])
        self.assertEqual(selected["spend_rub"].sum(), 5)
        self.assertEqual(list(selected["month"]), ["2025-01"])
        self.assertTrue(category_history(rows, []).empty)
        self.assertTrue(history_summary([])[0].empty)

    def test_category_comparison_caps_distinct_series_at_three(self):
        from history_view import category_history
        rows = [{"month":"2025-01","category_id":i,"category_name":str(i),"spend_rub":i} for i in range(1,6)]
        selected = category_history(rows, [1,1,2,3,4,5])
        self.assertEqual(set(selected["category_id"]), {1,2,3})


if __name__ == "__main__":
    unittest.main()
