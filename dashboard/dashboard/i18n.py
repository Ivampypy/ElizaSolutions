"""Explicit RU/EN display catalogue. API field names and values stay unchanged."""
from __future__ import annotations
import re
import pandas as pd

RU = {'Cashback planner · Eliza': 'Планировщик кэшбэка · Eliza',
 'Cashback plan for Oct to Dec 2025': 'План кэшбэка на октябрь — декабрь 2025',
 'Explore customer groups, score unseen customers, and inspect the categories, rates and economics behind the plan.': 'Изучайте '
                                                                                                                      'группы '
                                                                                                                      'клиентов, '
                                                                                                                      'рассчитывайте '
                                                                                                                      'предложения '
                                                                                                                      'для '
                                                                                                                      'новых '
                                                                                                                      'клиентов '
                                                                                                                      'и '
                                                                                                                      'оценивайте '
                                                                                                                      'категории, '
                                                                                                                      'ставки '
                                                                                                                      'и '
                                                                                                                      'экономику '
                                                                                                                      'плана.',
 'Theme': 'Тема',
 'Scenario budget': 'Бюджет сценария',
 'Share of nominal budget': 'Доля номинального бюджета',
 'Refresh data': 'Обновить данные',
 'Try again': 'Повторить',
 'Connected model · observed history': 'Подключённая модель · фактическая история',
 'October–December 2025': 'Октябрь — декабрь 2025',
 'The segment plan uses illustrative forecasts. Historical counts, category rules and the nominal budget come from the prepared data. Customer scoring shows its own model status below.': 'План '
                                                                                                                                                                                           'для '
                                                                                                                                                                                           'групп '
                                                                                                                                                                                           'использует '
                                                                                                                                                                                           'демонстрационные '
                                                                                                                                                                                           'прогнозы. '
                                                                                                                                                                                           'История, '
                                                                                                                                                                                           'ограничения '
                                                                                                                                                                                           'категорий '
                                                                                                                                                                                           'и '
                                                                                                                                                                                           'номинальный '
                                                                                                                                                                                           'бюджет '
                                                                                                                                                                                           'взяты '
                                                                                                                                                                                           'из '
                                                                                                                                                                                           'подготовленных '
                                                                                                                                                                                           'данных. '
                                                                                                                                                                                           'Статус '
                                                                                                                                                                                           'модели '
                                                                                                                                                                                           'для '
                                                                                                                                                                                           'расчёта '
                                                                                                                                                                                           'клиента '
                                                                                                                                                                                           'указан '
                                                                                                                                                                                           'ниже.',
 'Free budget': 'Свободный бюджет',
 'Overview': 'Обзор',
 'Customer scoring': 'Расчёт для клиента',
 'Segment planner': 'План по группам',
 'Categories': 'Категории',
 'Data & model': 'Данные и модель',
 'Customers in history': 'Клиентов в истории',
 'Source transactions': 'Исходных транзакций',
 'Forecast cashback payout': 'Прогноз выплаты кэшбэка',
 'The spending history behind the plan': 'История расходов для планирования',
 'Observed error-free positive purchases, across all categories. Historical change alone does not measure cashback effect.': 'Фактические '
                                                                                                                             'положительные '
                                                                                                                             'покупки '
                                                                                                                             'без '
                                                                                                                             'ошибок '
                                                                                                                             'по '
                                                                                                                             'всем '
                                                                                                                             'категориям. '
                                                                                                                             'Изменение '
                                                                                                                             'расходов '
                                                                                                                             'само '
                                                                                                                             'по '
                                                                                                                             'себе '
                                                                                                                             'не '
                                                                                                                             'доказывает '
                                                                                                                             'эффект '
                                                                                                                             'кэшбэка.',
 'Observed purchases': 'Фактические покупки',
 'Monthly purchases, ₽': 'Покупки за месяц, ₽',
 '2024: organic history · Jan–Sep 2025: randomized campaigns · Oct–Dec 2025: no observed outcomes.': '2024: '
                                                                                                     'органическая '
                                                                                                     'история '
                                                                                                     '· '
                                                                                                     'январь '
                                                                                                     '— '
                                                                                                     'сентябрь '
                                                                                                     '2025: '
                                                                                                     'рандомизированные '
                                                                                                     'кампании '
                                                                                                     '· '
                                                                                                     'октябрь '
                                                                                                     '— '
                                                                                                     'декабрь '
                                                                                                     '2025: '
                                                                                                     'фактических '
                                                                                                     'результатов '
                                                                                                     'нет.',
 'Where the scenario budget goes': 'Распределение бюджета сценария',
 'Nominal allocation by customer group, counted once over the quarter.': 'Номинальный бюджет по группам '
                                                                         'клиентов, учтённый один раз за '
                                                                         'квартал.',
 'Three different economic quantities': 'Три разных экономических показателя',
 'Nominal budget consumption': 'Номинальный расход бюджета',
 'Forecast payout': 'Прогноз выплаты',
 'Conditional profit proxy': 'Условная оценка прибыли',
 'Nominal cost uses the official 2024 baseline. Forecast payout uses predicted purchases. The profit proxy is category margin × additional spend − payout, assuming no partner funding; partner_share is missing, so this is a scenario assumption.': 'Номинальные '
                                                                                                                                                                                                                                                      'затраты '
                                                                                                                                                                                                                                                      'считаются '
                                                                                                                                                                                                                                                      'по '
                                                                                                                                                                                                                                                      'официальной '
                                                                                                                                                                                                                                                      'базе '
                                                                                                                                                                                                                                                      '2024 '
                                                                                                                                                                                                                                                      'года, '
                                                                                                                                                                                                                                                      'прогноз '
                                                                                                                                                                                                                                                      'выплаты '
                                                                                                                                                                                                                                                      '— '
                                                                                                                                                                                                                                                      'по '
                                                                                                                                                                                                                                                      'прогнозируемым '
                                                                                                                                                                                                                                                      'покупкам. '
                                                                                                                                                                                                                                                      'Условная '
                                                                                                                                                                                                                                                      'прибыль '
                                                                                                                                                                                                                                                      '= '
                                                                                                                                                                                                                                                      'маржа '
                                                                                                                                                                                                                                                      'категории '
                                                                                                                                                                                                                                                      '× '
                                                                                                                                                                                                                                                      'прирост '
                                                                                                                                                                                                                                                      'расходов '
                                                                                                                                                                                                                                                      '− '
                                                                                                                                                                                                                                                      'выплата. '
                                                                                                                                                                                                                                                      'Участие '
                                                                                                                                                                                                                                                      'партнёров '
                                                                                                                                                                                                                                                      'неизвестно: '
                                                                                                                                                                                                                                                      'отсутствие '
                                                                                                                                                                                                                                                      'их '
                                                                                                                                                                                                                                                      'финансирования '
                                                                                                                                                                                                                                                      '— '
                                                                                                                                                                                                                                                      'допущение '
                                                                                                                                                                                                                                                      'сценария.',
 'Score a customer the model has not seen': 'Рассчитать кэшбэк для нового клиента',
 'Select a row to inspect the customer, then run a prediction for their cashback categories and rates.': 'Выберите '
                                                                                                         'клиента '
                                                                                                         'в '
                                                                                                         'списке '
                                                                                                         'или '
                                                                                                         'таблице, '
                                                                                                         'изучите '
                                                                                                         'профиль '
                                                                                                         'и '
                                                                                                         'рассчитайте '
                                                                                                         'категории '
                                                                                                         'и '
                                                                                                         'ставки '
                                                                                                         'кэшбэка.',
 'Connected customer scorer. This cohort is checked against the model’s training-membership manifest.': 'Модель '
                                                                                                        'подключена. '
                                                                                                        'Для '
                                                                                                        'этой '
                                                                                                        'группы '
                                                                                                        'проверено '
                                                                                                        'отсутствие '
                                                                                                        'клиентов '
                                                                                                        'в '
                                                                                                        'списке '
                                                                                                        'обучения '
                                                                                                        'модели.',
 'No verified unseen customers are available for this model. Load an eligible customer cohort and its training-membership manifest.': 'Нет '
                                                                                                                                      'клиентов '
                                                                                                                                      'с '
                                                                                                                                      'подтверждённым '
                                                                                                                                      'отсутствием '
                                                                                                                                      'в '
                                                                                                                                      'обучении. '
                                                                                                                                      'Загрузите '
                                                                                                                                      'подходящую '
                                                                                                                                      'группу '
                                                                                                                                      'клиентов '
                                                                                                                                      'и '
                                                                                                                                      'список '
                                                                                                                                      'клиентов '
                                                                                                                                      'обучения '
                                                                                                                                      'модели.',
 'Find a customer': 'Найти клиента',
 'Customer ID, name or city': 'ID клиента, имя или город',
 'Customer groups': 'Группы клиентов',
 'No customers match these filters.': 'По выбранным фильтрам клиентов нет.',
 'Customer ID': 'ID клиента',
 'Customer': 'Клиент',
 'Group': 'Группа',
 'City': 'Город',
 'Approx. age': 'Примерный возраст',
 'Organic spend / month, ₽': 'Органические траты / месяц, ₽',
 'Active months': 'Активных месяцев',
 'Training membership': 'Участие в обучении',
 'Select customer': 'Выбрать клиента',
 'The customer selector remains available if the interactive table cannot load.': 'Если интерактивная '
                                                                                  'таблица не загрузилась, '
                                                                                  'выберите клиента в списке '
                                                                                  'выше.',
 'Organic spend / month': 'Органические траты / месяц',
 'Active organic months': 'Активных органических месяцев',
 'Cold start: no organic purchasing history. A no-offer result may be appropriate when evidence is limited.': 'Холодный '
                                                                                                              'старт: '
                                                                                                              'органической '
                                                                                                              'истории '
                                                                                                              'покупок '
                                                                                                              'нет. '
                                                                                                              'При '
                                                                                                              'недостатке '
                                                                                                              'данных '
                                                                                                              'модель '
                                                                                                              'может '
                                                                                                              'не '
                                                                                                              'выбрать '
                                                                                                              'предложение.',
 'Prediction setup': 'Параметры расчёта',
 'Maximum cashback categories': 'Максимум категорий кэшбэка',
 '**Offer period:** October–December 2025': '**Период предложения:** октябрь — декабрь 2025',
 '**Baseline:** zero cashback': '**База сравнения:** без кэшбэка',
 'The selected categories and rates remain fixed across all three months. Scoring one customer is an individual preview; the segment plan uses identical terms within each group.': 'Категории '
                                                                                                                                                                                    'и '
                                                                                                                                                                                    'ставки '
                                                                                                                                                                                    'одинаковы '
                                                                                                                                                                                    'все '
                                                                                                                                                                                    'три '
                                                                                                                                                                                    'месяца. '
                                                                                                                                                                                    'Расчёт '
                                                                                                                                                                                    'одного '
                                                                                                                                                                                    'клиента '
                                                                                                                                                                                    '— '
                                                                                                                                                                                    'предварительная '
                                                                                                                                                                                    'оценка; '
                                                                                                                                                                                    'в '
                                                                                                                                                                                    'групповом '
                                                                                                                                                                                    'плане '
                                                                                                                                                                                    'условия '
                                                                                                                                                                                    'одинаковы '
                                                                                                                                                                                    'для '
                                                                                                                                                                                    'всех '
                                                                                                                                                                                    'клиентов '
                                                                                                                                                                                    'группы.',
 'Predict cashback': 'Рассчитать кэшбэк',
 'Calculating customer recommendations…': 'Рассчитываем предложения для клиента…',
 'Run a prediction to see this customer’s recommended cashback categories, expected spending and cost details.': 'Запустите '
                                                                                                                 'расчёт, '
                                                                                                                 'чтобы '
                                                                                                                 'увидеть '
                                                                                                                 'категории '
                                                                                                                 'и '
                                                                                                                 'ставки '
                                                                                                                 'кэшбэка, '
                                                                                                                 'прогноз '
                                                                                                                 'расходов '
                                                                                                                 'и '
                                                                                                                 'подробные '
                                                                                                                 'затраты.',
 'Recommended cashback': 'Рекомендуемый кэшбэк',
 'Model prediction': 'Прогноз модели',
 'No positive cashback offer is selected under this scenario. The zero-cashback option remains available.': 'В '
                                                                                                            'этом '
                                                                                                            'сценарии '
                                                                                                            'предложение '
                                                                                                            'с '
                                                                                                            'положительной '
                                                                                                            'ставкой '
                                                                                                            'не '
                                                                                                            'выбрано. '
                                                                                                            'Вариант '
                                                                                                            'без '
                                                                                                            'кэшбэка '
                                                                                                            'остаётся '
                                                                                                            'доступным.',
 'Nominal cost · quarter': 'Номинальные затраты · квартал',
 'Forecast payout · quarter': 'Прогноз выплаты · квартал',
 'With cashback vs zero cashback': 'С кэшбэком и без него',
 'Zero cashback': 'Без кэшбэка',
 'Selected cashback': 'Выбранный кэшбэк',
 'Predicted purchases, ₽': 'Прогноз покупок, ₽',
 'The rate response behind the choice': 'Отклик на ставку кэшбэка',
 'Cashback rate, %': 'Ставка кэшбэка, %',
 'Predicted monthly spend, ₽': 'Прогноз трат за месяц, ₽',
 'Recommendation details': 'Подробности предложения',
 'Category': 'Категория',
 'Cashback, %': 'Кэшбэк, %',
 'Baseline / month, ₽': 'База / месяц, ₽',
 'Predicted / month, ₽': 'Прогноз / месяц, ₽',
 'Nominal cost / quarter, ₽': 'Номинальные затраты / квартал, ₽',
 'Payout / quarter, ₽': 'Выплата / квартал, ₽',
 'Conditional profit / quarter, ₽': 'Условная прибыль / квартал, ₽',
 'Download customer prediction CSV': 'Скачать расчёт клиента в CSV',
 'Prediction assumptions and model inputs': 'Допущения и входные признаки',
 'Available customer organic summaries. The live service loads the full declared candidate-feature schema from prepared inference data.': 'Доступные '
                                                                                                                                          'органические '
                                                                                                                                          'показатели '
                                                                                                                                          'клиента. '
                                                                                                                                          'Подключённый '
                                                                                                                                          'сервис '
                                                                                                                                          'загружает '
                                                                                                                                          'все '
                                                                                                                                          'заявленные '
                                                                                                                                          'признаки '
                                                                                                                                          'кандидатов '
                                                                                                                                          'из '
                                                                                                                                          'подготовленных '
                                                                                                                                          'данных.',
 'Customer history preview': 'История клиента',
 'Spending, ₽': 'Расходы, ₽',
 'No purchasing history is available for this customer.': 'История покупок этого клиента недоступна.',
 'One consistent plan for every customer group': 'Единые условия для каждой группы',
 'Groups are existing bank-profile labels, not fitted clusters. All customers in a group receive the same categories and rates for the quarter.': 'Группы '
                                                                                                                                                  'взяты '
                                                                                                                                                  'из '
                                                                                                                                                  'банковских '
                                                                                                                                                  'профилей, '
                                                                                                                                                  'а '
                                                                                                                                                  'не '
                                                                                                                                                  'получены '
                                                                                                                                                  'кластеризацией. '
                                                                                                                                                  'Всем '
                                                                                                                                                  'клиентам '
                                                                                                                                                  'одной '
                                                                                                                                                  'группы '
                                                                                                                                                  'назначаются '
                                                                                                                                                  'одинаковые '
                                                                                                                                                  'категории '
                                                                                                                                                  'и '
                                                                                                                                                  'ставки '
                                                                                                                                                  'на '
                                                                                                                                                  'квартал.',
 'Plan groups': 'Группы плана',
 'Plan categories': 'Категории плана',
 'This scenario selects no offers. The full nominal budget remains available.': 'В этом сценарии предложения '
                                                                                'не выбраны. Весь '
                                                                                'номинальный бюджет остаётся '
                                                                                'свободным.',
 'No plan rows match this selection.': 'В плане нет строк, соответствующих выбору.',
 'Customers': 'Клиентов',
 'Allocation by group': 'Распределение по группам',
 'Nominal cost, ₽': 'Номинальные затраты, ₽',
 'Cashback payout': 'Выплата кэшбэка',
 'Download scenario plan CSV': 'Скачать план сценария в CSV',
 'Export contains group-level planning estimates. It is not a validated customer submission file.': 'Экспорт '
                                                                                                    'содержит '
                                                                                                    'оценки '
                                                                                                    'плана '
                                                                                                    'по '
                                                                                                    'группам, '
                                                                                                    'а не '
                                                                                                    'проверенный '
                                                                                                    'файл '
                                                                                                    'индивидуальных '
                                                                                                    'назначений '
                                                                                                    'для '
                                                                                                    'отправки.',
 'Category economics and offer limits': 'Экономика категорий и ограничения',
 'The actual category catalog controls eligibility and feasible rates. Demand measures preference; it does not establish incremental response.': 'Доступность '
                                                                                                                                                 'категорий '
                                                                                                                                                 'и '
                                                                                                                                                 'ставок '
                                                                                                                                                 'определяется '
                                                                                                                                                 'исходным '
                                                                                                                                                 'справочником. '
                                                                                                                                                 'Спрос '
                                                                                                                                                 'показывает '
                                                                                                                                                 'предпочтения, '
                                                                                                                                                 'но '
                                                                                                                                                 'не '
                                                                                                                                                 'доказывает '
                                                                                                                                                 'прирост '
                                                                                                                                                 'от '
                                                                                                                                                 'кэшбэка.',
 'Show eligible categories only': 'Только доступные категории',
 'Eligible': 'Доступна',
 'Revenue margin': 'Маржа дохода',
 'Maximum cashback, %': 'Максимальный кэшбэк, %',
 'Allowed rates, %': 'Допустимые ставки, %',
 'Historical transactions': 'Транзакций в истории',
 'Largest organic categories': 'Крупнейшие органические категории',
 'Organic monthly purchases, ₽': 'Органические покупки / месяц, ₽',
 'Margin and feasible cashback': 'Маржа и допустимый кэшбэк',
 'Maximum rate, %': 'Максимальная ставка, %',
 'Category revenue margin': 'Доходная маржа категории',
 'No partner contribution is supplied in the category catalog. Forecast payout and conditional profit remain separate from nominal budget allocation.': 'Данные '
                                                                                                                                                        'о '
                                                                                                                                                        'финансировании '
                                                                                                                                                        'партнёрами '
                                                                                                                                                        'в '
                                                                                                                                                        'справочнике '
                                                                                                                                                        'отсутствуют. '
                                                                                                                                                        'Прогноз '
                                                                                                                                                        'выплаты '
                                                                                                                                                        'и '
                                                                                                                                                        'условная '
                                                                                                                                                        'прибыль '
                                                                                                                                                        'отделены '
                                                                                                                                                        'от '
                                                                                                                                                        'номинального '
                                                                                                                                                        'распределения '
                                                                                                                                                        'бюджета.',
 'Model readiness': 'Готовность модели',
 'Connected model': 'Модель подключена',
 'Scoring model': 'Модель расчёта',
 'Prepared model inputs': 'Подготовленных признаков',
 'Preparation checks passed': 'Проверок подготовки пройдено',
 'No fitted-model evaluation has been supplied. Accuracy, profit backtests and Qini curves will appear only when real evaluation results are available.': 'Оценка '
                                                                                                                                                          'обученной '
                                                                                                                                                          'модели '
                                                                                                                                                          'ещё '
                                                                                                                                                          'не '
                                                                                                                                                          'передана. '
                                                                                                                                                          'Метрики '
                                                                                                                                                          'точности, '
                                                                                                                                                          'проверки '
                                                                                                                                                          'прибыли '
                                                                                                                                                          'и '
                                                                                                                                                          'кривые '
                                                                                                                                                          'Qini '
                                                                                                                                                          'появятся '
                                                                                                                                                          'только '
                                                                                                                                                          'при '
                                                                                                                                                          'наличии '
                                                                                                                                                          'реальных '
                                                                                                                                                          'результатов '
                                                                                                                                                          'оценки.',
 'A chronological data contract': 'Хронология данных',
 'Purpose': 'Назначение',
 'Months': 'Месяцы',
 'Month indices': 'Индексы месяцев',
 'Organic': 'Органическая история',
 'Train': 'Обучение',
 'Validation': 'Валидация',
 'Test': 'Тест',
 'Inference': 'Прогноз',
 'Dataset': 'Набор данных',
 'Rows': 'Строк',
 'Columns': 'Столбцов',
 'What the model predicts': 'Что прогнозирует модель',
 'Error-free positive monthly category purchases, in rubles.': 'Положительные месячные покупки по категории '
                                                               'без ошибок, в рублях.',
 'Error-free positive target-month purchase spend in RUB; operational measure, not verified settlement.': 'Положительные '
                                                                                                          'покупки '
                                                                                                          'без '
                                                                                                          'ошибок '
                                                                                                          'за '
                                                                                                          'целевой '
                                                                                                          'месяц '
                                                                                                          'в '
                                                                                                          'рублях. '
                                                                                                          'Это '
                                                                                                          'операционный '
                                                                                                          'показатель, '
                                                                                                          'а '
                                                                                                          'не '
                                                                                                          'подтверждённый '
                                                                                                          'расчёт '
                                                                                                          'по '
                                                                                                          'транзакциям.',
 'Expected spending under cashback is contrasted with zero cashback. Individual causal uplift is not observed.': 'Ожидаемые '
                                                                                                                 'расходы '
                                                                                                                 'с '
                                                                                                                 'кэшбэком '
                                                                                                                 'сравниваются '
                                                                                                                 'с '
                                                                                                                 'вариантом '
                                                                                                                 'без '
                                                                                                                 'него. '
                                                                                                                 'Индивидуальный '
                                                                                                                 'причинный '
                                                                                                                 'эффект '
                                                                                                                 'непосредственно '
                                                                                                                 'не '
                                                                                                                 'наблюдается.',
 'Source data quality': 'Качество исходных данных',
 'The official nominal baseline retains all positive purchases, as required by the supplied validator. Modeling purchases exclude flagged transactions.': 'Официальная '
                                                                                                                                                          'номинальная '
                                                                                                                                                          'база '
                                                                                                                                                          'включает '
                                                                                                                                                          'все '
                                                                                                                                                          'положительные '
                                                                                                                                                          'покупки '
                                                                                                                                                          'по '
                                                                                                                                                          'правилу '
                                                                                                                                                          'валидатора. '
                                                                                                                                                          'Для '
                                                                                                                                                          'моделирования '
                                                                                                                                                          'покупки '
                                                                                                                                                          'с '
                                                                                                                                                          'признаками '
                                                                                                                                                          'ошибки '
                                                                                                                                                          'исключаются.',
 'Known limitations and preparation checks': 'Ограничения и проверки подготовки',
 'Model input schema and source provenance': 'Схема признаков и происхождение данных',
 'Unavailable': 'Нет данных',
 'City unavailable': 'Город не указан',
 'unavailable': 'нет данных',
 'mass': 'Массовый',
 'Mass': 'Массовый',
 'Affluent': 'Состоятельные',
 'Premium': 'Премиальные',
 'premium': 'Премиальные',
 'affluent': 'Состоятельные',
 'verified_unseen': 'Не участвовал в обучении',
 'live': 'Подключённая модель',
 'source': 'Источник',
 'issue': 'Проблема',
 'affected_count': 'Затронуто',
 'meaning': 'Описание',
 'check': 'Проверка',
 'passed': 'Пройдена',
 'details': 'Подробности',
 'True': 'Да',
 'False': 'Нет',
 'Customer ID is absent from the configured model training-customer manifest.': 'ID клиента отсутствует в '
                                                                                'настроенном списке клиентов '
                                                                                'обучения модели.',
 'This individual preview does not publish a campaign, reserve budget or establish segment-wide identical offers.': 'Этот '
                                                                                                                    'индивидуальный '
                                                                                                                    'расчёт '
                                                                                                                    'не '
                                                                                                                    'запускает '
                                                                                                                    'кампанию, '
                                                                                                                    'не '
                                                                                                                    'резервирует '
                                                                                                                    'бюджет '
                                                                                                                    'и '
                                                                                                                    'не '
                                                                                                                    'назначает '
                                                                                                                    'единые '
                                                                                                                    'предложения '
                                                                                                                    'группе.',
 "Preview allowance = 0.25% × three months × this customer's eligible organic baseline, scaled by the budget control.": 'Лимит '
                                                                                                                        'предварительного '
                                                                                                                        'расчёта '
                                                                                                                        '= '
                                                                                                                        '0,25% '
                                                                                                                        '× '
                                                                                                                        'три '
                                                                                                                        'месяца '
                                                                                                                        '× '
                                                                                                                        'органическая '
                                                                                                                        'база '
                                                                                                                        'клиента '
                                                                                                                        'в '
                                                                                                                        'доступных '
                                                                                                                        'категориях '
                                                                                                                        'с '
                                                                                                                        'учётом '
                                                                                                                        'доли '
                                                                                                                        'бюджета.',
 'One category and fixed rate apply throughout October–December 2025. At most three categories.': 'Категория '
                                                                                                  'и её '
                                                                                                  'ставка '
                                                                                                  'фиксируются '
                                                                                                  'на весь '
                                                                                                  'период '
                                                                                                  'октябрь — '
                                                                                                  'декабрь '
                                                                                                  '2025. '
                                                                                                  'Допускается '
                                                                                                  'максимум '
                                                                                                  'три '
                                                                                                  'категории.',
 'Partner contribution is unknown; profit proxy assumes no partner funding.': 'Вклад партнёра неизвестен; '
                                                                              'условная прибыль рассчитана '
                                                                              'без партнёрского '
                                                                              'финансирования.',
 'No confidence intervals or accuracy scores are available; model quality has not been established.': 'Доверительные '
                                                                                                      'интервалы '
                                                                                                      'и '
                                                                                                      'метрики '
                                                                                                      'точности '
                                                                                                      'недоступны; '
                                                                                                      'качество '
                                                                                                      'модели '
                                                                                                      'ещё '
                                                                                                      'не '
                                                                                                      'установлено.',
 'The predmodel notebook defines a hybrid classifier/regressor; no trained artifact or evaluation was supplied.': 'В '
                                                                                                                  'predmodel '
                                                                                                                  'задана '
                                                                                                                  'гибридная '
                                                                                                                  'архитектура '
                                                                                                                  'классификации '
                                                                                                                  'и '
                                                                                                                  'регрессии; '
                                                                                                                  'обученный '
                                                                                                                  'артефакт '
                                                                                                                  'и '
                                                                                                                  'результаты '
                                                                                                                  'оценки '
                                                                                                                  'ещё '
                                                                                                                  'не '
                                                                                                                  'переданы.',
 'Scoring uses the configured model service and training-membership manifest. Evaluation metrics have not been supplied.': 'Расчёт '
                                                                                                                           'использует '
                                                                                                                           'настроенный '
                                                                                                                           'сервис '
                                                                                                                           'модели '
                                                                                                                           'и '
                                                                                                                           'список '
                                                                                                                           'клиентов '
                                                                                                                           'обучения. '
                                                                                                                           'Метрики '
                                                                                                                           'оценки '
                                                                                                                           'ещё '
                                                                                                                           'не '
                                                                                                                           'переданы.',
 'Preparation checks validate data and features; they do not measure predictive accuracy.': 'Проверки '
                                                                                            'подготовки '
                                                                                            'подтверждают '
                                                                                            'корректность '
                                                                                            'данных и '
                                                                                            'признаков, а не '
                                                                                            'точность '
                                                                                            'прогнозирования.',
 'Time-based train/validation/test splits do not establish unseen customer IDs.': 'Разбиение на обучение, '
                                                                                  'валидацию и тест по '
                                                                                  'времени не определяет '
                                                                                  'новых клиентов по ID.',
 'Live customer eligibility is checked against the model manifest before every prediction.': 'Перед каждым '
                                                                                             'прогнозом '
                                                                                             'проверяется '
                                                                                             'отсутствие '
                                                                                             'клиента в '
                                                                                             'списке '
                                                                                             'обучения '
                                                                                             'подключённой '
                                                                                             'модели.',
 'Expected spend at rate minus expected spend at zero is a conditional contrast, not verified causal uplift.': 'Разность '
                                                                                                               'прогнозов '
                                                                                                               'при '
                                                                                                               'ставке '
                                                                                                               'кэшбэка '
                                                                                                               'и '
                                                                                                               'без '
                                                                                                               'него '
                                                                                                               '— '
                                                                                                               'условное '
                                                                                                               'сравнение, '
                                                                                                               'а '
                                                                                                               'не '
                                                                                                               'подтверждённый '
                                                                                                               'причинный '
                                                                                                               'прирост.',
 'Partner funding is unknown; profit is a conditional proxy assuming no partner contribution.': 'Партнёрское '
                                                                                                'финансирование '
                                                                                                'неизвестно; '
                                                                                                'прибыль — '
                                                                                                'условная '
                                                                                                'оценка без '
                                                                                                'участия '
                                                                                                'партнёра.',
 'partner_share is absent in supplied categories.csv; partner contributions cannot be verified.': 'В '
                                                                                                  'исходном '
                                                                                                  'categories.csv '
                                                                                                  'нет '
                                                                                                  'partner_share, '
                                                                                                  'поэтому '
                                                                                                  'вклад '
                                                                                                  'партнёров '
                                                                                                  'не '
                                                                                                  'подтверждён.',
 'Profile bank segments are observed labels, not newly fitted customer clusters.': 'Банковские сегменты '
                                                                                   'взяты из профилей, а не '
                                                                                   'получены новой '
                                                                                   'кластеризацией.',
 'Historical campaign differences are descriptive and do not establish causal effects.': 'Различия '
                                                                                         'исторических '
                                                                                         'кампаний носят '
                                                                                         'описательный '
                                                                                         'характер и не '
                                                                                         'устанавливают '
                                                                                         'причинный эффект.',
 'offers_log.csv has month values YYYY-MM, despite the dictionary describing month_index.': 'В '
                                                                                            'offers_log.csv '
                                                                                            'месяц записан '
                                                                                            'как YYYY-MM, '
                                                                                            'хотя словарь '
                                                                                            'описывает '
                                                                                            'month_index.',
 'transactions.csv includes cashback_rub, absent from the documented transaction schema.': 'В '
                                                                                           'transactions.csv '
                                                                                           'есть '
                                                                                           'cashback_rub, '
                                                                                           'отсутствующий в '
                                                                                           'документированной '
                                                                                           'схеме '
                                                                                           'транзакций.',
 'Customer age is approximate at December 2024, while income/city/bank group are undated descriptive snapshots excluded from primary model inputs.': 'Возраст '
                                                                                                                                                     'рассчитан '
                                                                                                                                                     'приблизительно '
                                                                                                                                                     'на '
                                                                                                                                                     'декабрь '
                                                                                                                                                     '2024. '
                                                                                                                                                     'Доход, '
                                                                                                                                                     'город '
                                                                                                                                                     'и '
                                                                                                                                                     'банковская '
                                                                                                                                                     'группа '
                                                                                                                                                     '— '
                                                                                                                                                     'недатированные '
                                                                                                                                                     'снимки, '
                                                                                                                                                     'исключённые '
                                                                                                                                                     'из '
                                                                                                                                                     'основных '
                                                                                                                                                     'признаков '
                                                                                                                                                     'модели.',
 'Organic cold-start means no error-free positive purchases in 2024; distinct from no transactions in the full supplied history.': 'Органический '
                                                                                                                                   'холодный '
                                                                                                                                   'старт '
                                                                                                                                   'означает '
                                                                                                                                   'отсутствие '
                                                                                                                                   'положительных '
                                                                                                                                   'покупок '
                                                                                                                                   'без '
                                                                                                                                   'ошибок '
                                                                                                                                   'в '
                                                                                                                                   '2024, '
                                                                                                                                   'а '
                                                                                                                                   'не '
                                                                                                                                   'отсутствие '
                                                                                                                                   'любых '
                                                                                                                                   'транзакций '
                                                                                                                                   'за '
                                                                                                                                   'всю '
                                                                                                                                   'историю.',
 'transactions_before_client_since_year': 'Транзакции раньше заявленного года начала обслуживания',
 'profile_card_count_disagreement': 'Несовпадение числа карт в профиле и реестре',
 'missing_partner_share': 'Нет данных о финансировании партнёров',
 'untimed_mutable_profiles': 'Изменяемые профили без дат действия',
 'Historical joining-year profile fields are unreliable; tenure excluded from inputs.': 'Год начала '
                                                                                        'обслуживания в '
                                                                                        'профиле ненадёжен; '
                                                                                        'стаж обслуживания '
                                                                                        'исключён из '
                                                                                        'признаков.',
 'Profile snapshot card count disagrees with cards file; omitted from compact baseline.': 'Количество карт в '
                                                                                          'профиле не '
                                                                                          'совпадает с '
                                                                                          'реестром; оно '
                                                                                          'исключено из '
                                                                                          'компактной базы.',
 'No verified partner funding; never substitute zero funding as an observed fact.': 'Подтверждённого '
                                                                                    'финансирования '
                                                                                    'партнёром нет; ноль '
                                                                                    'нельзя подставлять как '
                                                                                    'наблюдаемый факт.',
 'Income, bank segment, location and mutable profiles excluded from predictive and clustering allowlists.': 'Доход, '
                                                                                                            'банковский '
                                                                                                            'сегмент, '
                                                                                                            'местоположение '
                                                                                                            'и '
                                                                                                            'изменяемые '
                                                                                                            'профили '
                                                                                                            'исключены '
                                                                                                            'из '
                                                                                                            'списков '
                                                                                                            'признаков '
                                                                                                            'прогнозирования '
                                                                                                            'и '
                                                                                                            'кластеризации.',
 'complete unique training universe': 'Полный набор уникальных строк обучения',
 'complete unique candidate universe': 'Полный набор уникальных кандидатов',
 'all customers retained': 'Все клиенты сохранены',
 'eligible categories only': 'Только доступные категории',
 'no missing primary targets': 'Нет пропущенных основных целевых значений',
 'strict cutoff': 'Строгое соблюдение границы истории',
 'no target in inference or X': 'Целевой признак отсутствует в прогнозных данных и X',
 'no identifiers/split/snapshot in X': 'В X нет идентификаторов, разбиения и снимков',
 'identical feature schema': 'Одинаковая схема признаков',
 'training: no infinite values': 'Обучение: нет бесконечных значений',
 'inference: no infinite values': 'Прогноз: нет бесконечных значений',
 'customer: no infinite values': 'Клиенты: нет бесконечных значений',
 'categoricals stay human readable': 'Категориальные признаки сохранены читаемыми',
 'inference categorical domains': 'Допустимые категории в прогнозных данных',
 'undefined percentage target preserved': 'Неопределённая относительная цель сохранена',
 'feasible positive rates': 'Допустимые положительные ставки',
 'zero rate in every cell': 'Нулевая ставка присутствует в каждой ячейке',
 'fixed three-month policy': 'Фиксированная политика на три месяца',
 'fixed horizon exposure metadata': 'Фиксированные метаданные воздействия на горизонт',
 'frozen history across future months': 'История заморожена для будущих месяцев',
 'targets and treatments align by keys': 'Цели и воздействия совпадают по ключам',
 'raw source samples match panel': 'Выборки исходных данных совпадают с панелью',
 'independent historical window calculations': 'Независимая проверка исторических окон',
 'target/future spending mutation cannot change historical inputs': 'Изменение будущих трат не меняет '
                                                                    'исторические признаки',
 'customer199 complete cold-start history': 'Полная история холодного старта клиента 199',
 'customer handoff unique': 'Уникальность клиентского набора',
 'dictionary covers every export column': 'Словарь покрывает все экспортируемые столбцы',
 'CSV round trip training_data': 'Проверка записи и чтения training_data.csv',
 'CSV round trip inference_data': 'Проверка записи и чтения inference_data.csv',
 'CSV round trip customer_features': 'Проверка записи и чтения customer_features.csv',
 'Select': 'Выбрать',
 'Action': 'Действие',
 'Language': 'Язык',
 'CatBoost classifier + regressor': 'CatBoost: классификатор + регрессия',
 'Appearance': 'Режим',
 'Light': 'Светлая',
 'Dark': 'Тёмная',
 'Selected': 'Выбран',
 'Customer page': 'Страница клиентов',
 'Customers per page': 'Клиентов на странице',
 'Verified': 'Проверено',
 'History view': 'Вид истории',
 'Total spending': 'Все расходы',
 'By category': 'По категориям',
 'Total monthly spending': 'Общие расходы по месяцам',
 'Top categories': 'Крупнейшие категории',
 'Compare up to three categories': 'Сравнить до трёх категорий',
 'Select up to three categories to compare their history.': 'Выберите до трёх категорий для сравнения '
                                                            'истории.',
 'There are no purchases in the supplied history.': 'В доступной истории покупок нет.',
 'There are no purchases in the selected categories.': 'В выбранных категориях покупок нет.',
 'Only supplied historical months are shown; no future outcomes are added.': 'Показаны только месяцы из '
                                                                             'доступной истории. Будущие '
                                                                             'результаты не добавляются.',
 'Trained model · source data': 'Обученная модель · исходные данные',
 'Cashback prediction for a source customer': 'Прогноз кэшбэка для клиента',
 'Customer cohort': 'Группа клиентов для расчёта',
 'All source customers': 'Все клиенты источника',
 'Not used in training': 'Не участвовали в обучении',
 'Trained': 'Обучался',
 'Unseen': 'Не обучался',
 'Not verified': 'Не проверено',
 'No source customers are outside the loaded model’s training set.': 'В источнике нет клиентов, не '
                                                                     'участвовавших в обучении загруженной '
                                                                     'модели.',
 'No source customers are available.': 'В источнике нет доступных клиентов.',
 'Bank tier': 'Банковский сегмент',
 'Model segment': 'Сегмент модели',
 'Quarter totals': 'Итоги за квартал',
 'Observed purchasing history from the source data.': 'Фактическая история покупок из исходных данных.',
 'No offers are selected within this budget. The source history and model remain available.': 'В пределах '
                                                                                              'этого бюджета '
                                                                                              'предложения '
                                                                                              'не выбраны. '
                                                                                              'Исходная '
                                                                                              'история и '
                                                                                              'модель '
                                                                                              'остаются '
                                                                                              'доступны.',
 'Groups come from the loaded segmentation artifacts. All customers in a group receive the same selected categories and rates for the quarter.': 'Группы '
                                                                                                                                                 'взяты '
                                                                                                                                                 'из '
                                                                                                                                                 'загруженных '
                                                                                                                                                 'артефактов '
                                                                                                                                                 'сегментации. '
                                                                                                                                                 'Клиентам '
                                                                                                                                                 'одной '
                                                                                                                                                 'группы '
                                                                                                                                                 'назначаются '
                                                                                                                                                 'одинаковые '
                                                                                                                                                 'выбранные '
                                                                                                                                                 'категории '
                                                                                                                                                 'и '
                                                                                                                                                 'ставки '
                                                                                                                                                 'на '
                                                                                                                                                 'квартал.',
 'Model architecture': 'Архитектура модели',
 'Model version': 'Версия модели',
 'Predictions use the configured trained model and its declared input schema. Preparation checks and model evaluation are shown separately.': 'Прогнозы '
                                                                                                                                              'рассчитываются '
                                                                                                                                              'настроенной '
                                                                                                                                              'обученной '
                                                                                                                                              'моделью '
                                                                                                                                              'по '
                                                                                                                                              'заявленной '
                                                                                                                                              'схеме '
                                                                                                                                              'признаков. '
                                                                                                                                              'Проверки '
                                                                                                                                              'подготовки '
                                                                                                                                              'данных '
                                                                                                                                              'показаны '
                                                                                                                                              'отдельно '
                                                                                                                                              'от '
                                                                                                                                              'оценки '
                                                                                                                                              'модели.',
 'The loaded artifacts contain no evaluation metrics. No accuracy or profit score is inferred.': 'В '
                                                                                                 'загруженных '
                                                                                                 'артефактах '
                                                                                                 'нет метрик '
                                                                                                 'оценки. '
                                                                                                 'Точность '
                                                                                                 'или '
                                                                                                 'прибыль не '
                                                                                                 'подставляются '
                                                                                                 'предположительно.',
 'Metric': 'Метрика',
 'Value': 'Значение',
 'Evaluation data': 'Данные оценки',
 'Notes': 'Примечания',
 'Forecast difference · scenario': 'Разница прогнозов · сценарий',
 'Forecast difference · quarter': 'Разница прогнозов · квартал',
 'Forecast difference / quarter, ₽': 'Разница прогнозов / квартал, ₽',
 'Forecast difference and payout': 'Разница прогнозов и выплаты',
 'Forecast difference': 'Разница прогнозов',
 'A trained model and source data are required. No generated fallback is enabled.': 'Необходимы обученная '
                                                                                    'модель и исходные '
                                                                                    'данные. Подстановка '
                                                                                    'сгенерированных '
                                                                                    'значений отключена.',
 'Loaded model': 'Загруженная модель',
 'Nominal cost uses the official organic baseline; payout uses model-predicted purchases. Forecast differences are not established causal effects. The displayed margin-minus-payout proxy assumes no partner funding and is not observed incremental profit.': 'Номинальные '
                                                                                                                                                                                                                                                                'затраты '
                                                                                                                                                                                                                                                                'рассчитаны '
                                                                                                                                                                                                                                                                'по '
                                                                                                                                                                                                                                                                'официальной '
                                                                                                                                                                                                                                                                'органической '
                                                                                                                                                                                                                                                                'базе, '
                                                                                                                                                                                                                                                                'выплаты '
                                                                                                                                                                                                                                                                '— '
                                                                                                                                                                                                                                                                'по '
                                                                                                                                                                                                                                                                'прогнозам '
                                                                                                                                                                                                                                                                'покупок '
                                                                                                                                                                                                                                                                'модели. '
                                                                                                                                                                                                                                                                'Разница '
                                                                                                                                                                                                                                                                'прогнозов '
                                                                                                                                                                                                                                                                'не '
                                                                                                                                                                                                                                                                'является '
                                                                                                                                                                                                                                                                'установленным '
                                                                                                                                                                                                                                                                'причинным '
                                                                                                                                                                                                                                                                'эффектом. '
                                                                                                                                                                                                                                                                'Условная '
                                                                                                                                                                                                                                                                'оценка '
                                                                                                                                                                                                                                                                '«маржа '
                                                                                                                                                                                                                                                                'минус '
                                                                                                                                                                                                                                                                'выплата» '
                                                                                                                                                                                                                                                                'предполагает '
                                                                                                                                                                                                                                                                'отсутствие '
                                                                                                                                                                                                                                                                'партнёрского '
                                                                                                                                                                                                                                                                'финансирования '
                                                                                                                                                                                                                                                                'и '
                                                                                                                                                                                                                                                                'не '
                                                                                                                                                                                                                                                                'равна '
                                                                                                                                                                                                                                                                'наблюдаемой '
                                                                                                                                                                                                                                                                'дополнительной '
                                                                                                                                                                                                                                                                'прибыли.',
 'CatBoost two-stage hurdle: purchase probability × positive-spend regression': 'CatBoost, двухэтапная '
                                                                                'модель: вероятность покупки '
                                                                                '× регрессия положительных '
                                                                                'расходов',
 'Customer ID appears in the January–May 2025 training split used by notebook 03. This is scoring a known customer, not an unseen-customer evaluation.': 'ID '
                                                                                                                                                         'клиента '
                                                                                                                                                         'присутствует '
                                                                                                                                                         'в '
                                                                                                                                                         'обучающем '
                                                                                                                                                         'наборе '
                                                                                                                                                         'за '
                                                                                                                                                         'январь '
                                                                                                                                                         '— '
                                                                                                                                                         'май '
                                                                                                                                                         '2025 '
                                                                                                                                                         'из '
                                                                                                                                                         'ноутбука '
                                                                                                                                                         '03. '
                                                                                                                                                         'Это '
                                                                                                                                                         'расчёт '
                                                                                                                                                         'для '
                                                                                                                                                         'известного '
                                                                                                                                                         'клиента, '
                                                                                                                                                         'а '
                                                                                                                                                         'не '
                                                                                                                                                         'оценка '
                                                                                                                                                         'качества '
                                                                                                                                                         'на '
                                                                                                                                                         'новом '
                                                                                                                                                         'клиенте.',
 'Customer ID is absent from the actual January–May 2025 model training rows.': 'ID клиента отсутствует в '
                                                                                'фактических строках '
                                                                                'обучения модели за январь — '
                                                                                'май 2025.',
 'Scoring uses the fitted local CatBoost classifier and conditional-positive spending regressor from notebook 03.': 'Расчёт '
                                                                                                                    'использует '
                                                                                                                    'обученные '
                                                                                                                    'локальные '
                                                                                                                    'модели '
                                                                                                                    'CatBoost '
                                                                                                                    'из '
                                                                                                                    'ноутбука '
                                                                                                                    '03: '
                                                                                                                    'классификатор '
                                                                                                                    'покупки '
                                                                                                                    'и '
                                                                                                                    'регрессию '
                                                                                                                    'расходов '
                                                                                                                    'при '
                                                                                                                    'положительной '
                                                                                                                    'покупке.',
 'Expected spending equals purchase probability times nonnegative conditional-positive expected spending, in rubles.': 'Ожидаемые '
                                                                                                                       'расходы '
                                                                                                                       'в '
                                                                                                                       'рублях '
                                                                                                                       'равны '
                                                                                                                       'вероятности '
                                                                                                                       'покупки, '
                                                                                                                       'умноженной '
                                                                                                                       'на '
                                                                                                                       'неотрицательный '
                                                                                                                       'прогноз '
                                                                                                                       'расходов '
                                                                                                                       'при '
                                                                                                                       'положительной '
                                                                                                                       'покупке.',
 'Training membership is reconstructed from the supplied notebook and hash-verified training CSV; the CBM format does not contain customer IDs.': 'Участие '
                                                                                                                                                  'клиентов '
                                                                                                                                                  'в '
                                                                                                                                                  'обучении '
                                                                                                                                                  'восстановлено '
                                                                                                                                                  'по '
                                                                                                                                                  'исходному '
                                                                                                                                                  'ноутбуку '
                                                                                                                                                  'и '
                                                                                                                                                  'CSV '
                                                                                                                                                  'с '
                                                                                                                                                  'проверенным '
                                                                                                                                                  'хешем. '
                                                                                                                                                  'Формат '
                                                                                                                                                  'CBM '
                                                                                                                                                  'не '
                                                                                                                                                  'содержит '
                                                                                                                                                  'ID '
                                                                                                                                                  'клиентов.',
 'The test metrics use August–September 2025 observations; the time-based split does not establish unseen-customer generalization.': 'Тестовые '
                                                                                                                                     'метрики '
                                                                                                                                     'рассчитаны '
                                                                                                                                     'по '
                                                                                                                                     'наблюдениям '
                                                                                                                                     'августа '
                                                                                                                                     '— '
                                                                                                                                     'сентября '
                                                                                                                                     '2025. '
                                                                                                                                     'Разбиение '
                                                                                                                                     'по '
                                                                                                                                     'времени '
                                                                                                                                     'не '
                                                                                                                                     'подтверждает '
                                                                                                                                     'качество '
                                                                                                                                     'на '
                                                                                                                                     'клиентах, '
                                                                                                                                     'отсутствовавших '
                                                                                                                                     'в '
                                                                                                                                     'обучении.',
 'Training has one-step historical forecasts. October–December predictions use history frozen at September 2025; multi-step calibration has not been established.': 'Обучение '
                                                                                                                                                                    'использовало '
                                                                                                                                                                    'прогноз '
                                                                                                                                                                    'на '
                                                                                                                                                                    'один '
                                                                                                                                                                    'исторический '
                                                                                                                                                                    'месяц. '
                                                                                                                                                                    'Прогнозы '
                                                                                                                                                                    'октября '
                                                                                                                                                                    '— '
                                                                                                                                                                    'декабря '
                                                                                                                                                                    'основаны '
                                                                                                                                                                    'на '
                                                                                                                                                                    'истории '
                                                                                                                                                                    'по '
                                                                                                                                                                    'сентябрь '
                                                                                                                                                                    '2025; '
                                                                                                                                                                    'калибровка '
                                                                                                                                                                    'многошагового '
                                                                                                                                                                    'прогноза '
                                                                                                                                                                    'не '
                                                                                                                                                                    'установлена.',
 'Treatment contrasts are conditional model predictions, not observed individual causal uplift.': 'Сравнение '
                                                                                                  'ставок — '
                                                                                                  'это '
                                                                                                  'условные '
                                                                                                  'прогнозы '
                                                                                                  'модели, а '
                                                                                                  'не '
                                                                                                  'наблюдаемый '
                                                                                                  'индивидуальный '
                                                                                                  'причинный '
                                                                                                  'эффект.',
 'Partner funding is absent from the source catalog, so margin-minus-payout is a conditional profit proxy.': 'Партнёрское '
                                                                                                             'финансирование '
                                                                                                             'в '
                                                                                                             'исходном '
                                                                                                             'справочнике '
                                                                                                             'отсутствует, '
                                                                                                             'поэтому '
                                                                                                             '«маржа '
                                                                                                             'минус '
                                                                                                             'выплата» '
                                                                                                             'является '
                                                                                                             'условной '
                                                                                                             'оценкой '
                                                                                                             'прибыли.',
 'All 1,535 supplied source customers appear in the chronological training split. No unseen customer cohort is supplied.': 'Все '
                                                                                                                           '1 '
                                                                                                                           '535 '
                                                                                                                           'клиентов '
                                                                                                                           'источника '
                                                                                                                           'присутствуют '
                                                                                                                           'в '
                                                                                                                           'хронологическом '
                                                                                                                           'обучающем '
                                                                                                                           'наборе. '
                                                                                                                           'Группа '
                                                                                                                           'клиентов, '
                                                                                                                           'не '
                                                                                                                           'участвовавших '
                                                                                                                           'в '
                                                                                                                           'обучении, '
                                                                                                                           'не '
                                                                                                                           'предоставлена.',
 'Fitted segment assignments come from customer_segments.csv. No serialized clustering pipeline is supplied for new customers.': 'Готовые '
                                                                                                                                 'назначения '
                                                                                                                                 'сегментов '
                                                                                                                                 'взяты '
                                                                                                                                 'из '
                                                                                                                                 'customer_segments.csv. '
                                                                                                                                 'Сохранённый '
                                                                                                                                 'конвейер '
                                                                                                                                 'кластеризации '
                                                                                                                                 'для '
                                                                                                                                 'новых '
                                                                                                                                 'клиентов '
                                                                                                                                 'не '
                                                                                                                                 'предоставлен.',
 "Default offers reproduce segment_offers_summary.csv and submission.csv; reduced budgets rerun notebook 05's MILP on saved model forecasts.": 'Предложения '
                                                                                                                                               'по '
                                                                                                                                               'умолчанию '
                                                                                                                                               'воспроизводят '
                                                                                                                                               'segment_offers_summary.csv '
                                                                                                                                               'и '
                                                                                                                                               'submission.csv. '
                                                                                                                                               'Для '
                                                                                                                                               'уменьшенного '
                                                                                                                                               'бюджета '
                                                                                                                                               'повторно '
                                                                                                                                               'решается '
                                                                                                                                               'задача '
                                                                                                                                               'MILP '
                                                                                                                                               'из '
                                                                                                                                               'ноутбука '
                                                                                                                                               '05 '
                                                                                                                                               'по '
                                                                                                                                               'сохранённым '
                                                                                                                                               'прогнозам '
                                                                                                                                               'модели.',
 'Optimizer objective is conditional profit proxy + 0.005 × forecast spending difference, exactly as notebook 05. This is not the 0.3 client-value coefficient in offer_rules.json.': 'Цель '
                                                                                                                                                                                      'оптимизации '
                                                                                                                                                                                      'совпадает '
                                                                                                                                                                                      'с '
                                                                                                                                                                                      'ноутбуком '
                                                                                                                                                                                      '05: '
                                                                                                                                                                                      'условная '
                                                                                                                                                                                      'прибыль '
                                                                                                                                                                                      '+ '
                                                                                                                                                                                      '0,005 '
                                                                                                                                                                                      '× '
                                                                                                                                                                                      'разница '
                                                                                                                                                                                      'прогнозов '
                                                                                                                                                                                      'расходов. '
                                                                                                                                                                                      'Это '
                                                                                                                                                                                      'не '
                                                                                                                                                                                      'коэффициент '
                                                                                                                                                                                      'клиентской '
                                                                                                                                                                                      'ценности '
                                                                                                                                                                                      '0,3 '
                                                                                                                                                                                      'из '
                                                                                                                                                                                      'offer_rules.json.',
 'Forecast spend at a rate minus forecast spend at zero is a conditional model contrast, not demonstrated causal uplift.': 'Прогноз '
                                                                                                                           'расходов '
                                                                                                                           'при '
                                                                                                                           'ставке '
                                                                                                                           'минус '
                                                                                                                           'прогноз '
                                                                                                                           'без '
                                                                                                                           'кэшбэка '
                                                                                                                           '— '
                                                                                                                           'условное '
                                                                                                                           'сравнение '
                                                                                                                           'модели, '
                                                                                                                           'а '
                                                                                                                           'не '
                                                                                                                           'доказанный '
                                                                                                                           'причинный '
                                                                                                                           'прирост.',
 'Partner funding is not supplied; the margin-minus-payout financial metric is conditional on no partner contribution.': 'Данные '
                                                                                                                         'о '
                                                                                                                         'финансировании '
                                                                                                                         'партнёрами '
                                                                                                                         'не '
                                                                                                                         'предоставлены. '
                                                                                                                         'Показатель '
                                                                                                                         '«маржа '
                                                                                                                         'минус '
                                                                                                                         'выплата» '
                                                                                                                         'рассчитан '
                                                                                                                         'при '
                                                                                                                         'условии '
                                                                                                                         'отсутствия '
                                                                                                                         'вклада '
                                                                                                                         'партнёра.',
 'The model was evaluated on one-step historical months; frozen-cutoff October–December forecasts are a multi-step extrapolation without observed outcomes.': 'Модель '
                                                                                                                                                              'оценивалась '
                                                                                                                                                              'на '
                                                                                                                                                              'прогнозах '
                                                                                                                                                              'одного '
                                                                                                                                                              'исторического '
                                                                                                                                                              'месяца. '
                                                                                                                                                              'Прогноз '
                                                                                                                                                              'октября '
                                                                                                                                                              '— '
                                                                                                                                                              'декабря '
                                                                                                                                                              'с '
                                                                                                                                                              'замороженной '
                                                                                                                                                              'историей '
                                                                                                                                                              '— '
                                                                                                                                                              'многошаговая '
                                                                                                                                                              'экстраполяция '
                                                                                                                                                              'без '
                                                                                                                                                              'фактических '
                                                                                                                                                              'результатов.',
 'Saved notebook 03 evaluation on held-out months; source customers also appear in training.': 'Сохранённая '
                                                                                               'оценка из '
                                                                                               'ноутбука 03 '
                                                                                               'на '
                                                                                               'отложенных '
                                                                                               'месяцах; '
                                                                                               'клиенты '
                                                                                               'источника '
                                                                                               'также '
                                                                                               'присутствуют '
                                                                                               'в обучении.',
 'Selected from trained-model candidate predictions using the supplied optimizer objective, category limits and nominal budget.': 'Выбрано '
                                                                                                                                  'по '
                                                                                                                                  'прогнозам '
                                                                                                                                  'обученной '
                                                                                                                                  'модели '
                                                                                                                                  'с '
                                                                                                                                  'исходной '
                                                                                                                                  'целью '
                                                                                                                                  'оптимизации, '
                                                                                                                                  'ограничениями '
                                                                                                                                  'категорий '
                                                                                                                                  'и '
                                                                                                                                  'номинального '
                                                                                                                                  'бюджета.',
 'This is a preview for a source customer; training membership is explicitly reported. It does not change the saved group campaign.': 'Это '
                                                                                                                                      'предварительный '
                                                                                                                                      'расчёт '
                                                                                                                                      'для '
                                                                                                                                      'клиента '
                                                                                                                                      'источника '
                                                                                                                                      'с '
                                                                                                                                      'явным '
                                                                                                                                      'указанием '
                                                                                                                                      'участия '
                                                                                                                                      'в '
                                                                                                                                      'обучении. '
                                                                                                                                      'Он '
                                                                                                                                      'не '
                                                                                                                                      'меняет '
                                                                                                                                      'сохранённую '
                                                                                                                                      'групповую '
                                                                                                                                      'кампанию.',
 "Preview nominal allowance is 0.25% × three months × this customer's eligible organic baseline, scaled by the budget control.": 'Номинальный '
                                                                                                                                 'лимит '
                                                                                                                                 'предварительного '
                                                                                                                                 'расчёта '
                                                                                                                                 '= '
                                                                                                                                 '0,25% '
                                                                                                                                 '× '
                                                                                                                                 'три '
                                                                                                                                 'месяца '
                                                                                                                                 '× '
                                                                                                                                 'органическая '
                                                                                                                                 'база '
                                                                                                                                 'клиента '
                                                                                                                                 'в '
                                                                                                                                 'доступных '
                                                                                                                                 'категориях '
                                                                                                                                 'с '
                                                                                                                                 'учётом '
                                                                                                                                 'выбранной '
                                                                                                                                 'доли '
                                                                                                                                 'бюджета.',
 'A zero organic baseline has zero nominal budget cost under the supplied rules; predicted cashback payout can still be positive.': 'При '
                                                                                                                                    'нулевой '
                                                                                                                                    'органической '
                                                                                                                                    'базе '
                                                                                                                                    'номинальные '
                                                                                                                                    'затраты '
                                                                                                                                    'по '
                                                                                                                                    'исходным '
                                                                                                                                    'правилам '
                                                                                                                                    'равны '
                                                                                                                                    'нулю, '
                                                                                                                                    'но '
                                                                                                                                    'прогноз '
                                                                                                                                    'выплаты '
                                                                                                                                    'кэшбэка '
                                                                                                                                    'может '
                                                                                                                                    'быть '
                                                                                                                                    'положительным.',
 'At most three categories use a fixed rate throughout October–December 2025.': 'Не более трёх категорий с '
                                                                                'фиксированной ставкой на '
                                                                                'весь период октября — '
                                                                                'декабря 2025.',
 'The saved model was trained on a one-step target. Multi-step policy forecasts are extrapolations, not observed outcomes or causal estimates.': 'Сохранённая '
                                                                                                                                                 'модель '
                                                                                                                                                 'обучалась '
                                                                                                                                                 'на '
                                                                                                                                                 'одномесячной '
                                                                                                                                                 'цели. '
                                                                                                                                                 'Многошаговые '
                                                                                                                                                 'прогнозы '
                                                                                                                                                 'политики '
                                                                                                                                                 'являются '
                                                                                                                                                 'экстраполяцией, '
                                                                                                                                                 'а '
                                                                                                                                                 'не '
                                                                                                                                                 'фактическими '
                                                                                                                                                 'результатами '
                                                                                                                                                 'или '
                                                                                                                                                 'оценкой '
                                                                                                                                                 'причинного '
                                                                                                                                                 'эффекта.',
 'Financial proxy assumes no partner funding. No confidence intervals were supplied.': 'Условная финансовая '
                                                                                       'оценка предполагает '
                                                                                       'отсутствие '
                                                                                       'партнёрского '
                                                                                       'финансирования. '
                                                                                       'Доверительные '
                                                                                       'интервалы не '
                                                                                       'предоставлены.',
 'Source data and trained model artifacts only; no generated customer records, purchases, model scores or response curves.': 'Используются '
                                                                                                                             'только '
                                                                                                                             'исходные '
                                                                                                                             'данные '
                                                                                                                             'и '
                                                                                                                             'обученные '
                                                                                                                             'модели. '
                                                                                                                             'Сгенерированные '
                                                                                                                             'клиенты, '
                                                                                                                             'покупки, '
                                                                                                                             'оценки '
                                                                                                                             'и '
                                                                                                                             'кривые '
                                                                                                                             'отклика '
                                                                                                                             'не '
                                                                                                                             'подставляются.',
 'test_mae_rub': 'MAE на тесте, ₽',
 'test_rmse_rub': 'RMSE на тесте, ₽',
 'actual_mean_rub': 'Средние фактические траты, ₽',
 'predicted_mean_rub': 'Средний прогноз трат, ₽',
 'calibration_ratio': 'Отношение прогноза к факту',
 'test: 2025-08 to 2025-09': 'Тест: август — сентябрь 2025',
 'History is frozen at September 2025. Held-out months do not imply held-out customers. Training membership is reconstructed from the supplied notebook and hash-verified training rows.': 'История '
                                                                                                                                                                                           'заморожена '
                                                                                                                                                                                           'на '
                                                                                                                                                                                           'сентябре '
                                                                                                                                                                                           '2025. '
                                                                                                                                                                                           'Отложенные '
                                                                                                                                                                                           'месяцы '
                                                                                                                                                                                           'не '
                                                                                                                                                                                           'означают '
                                                                                                                                                                                           'новых '
                                                                                                                                                                                           'клиентов. '
                                                                                                                                                                                           'Участие '
                                                                                                                                                                                           'в '
                                                                                                                                                                                           'обучении '
                                                                                                                                                                                           'восстановлено '
                                                                                                                                                                                           'по '
                                                                                                                                                                                           'исходному '
                                                                                                                                                                                           'ноутбуку '
                                                                                                                                                                                           'и '
                                                                                                                                                                                           'строкам '
                                                                                                                                                                                           'обучающего '
                                                                                                                                                                                           'набора '
                                                                                                                                                                                           'с '
                                                                                                                                                                                           'проверенным '
                                                                                                                                                                                           'хешем.'}
CATEGORY_EN = {'Супермаркеты': 'Supermarkets',
 'Магазины у дома': 'Convenience stores',
 'Универмаги и дискаунтеры': 'Department stores and discounters',
 'АЗС': 'Fuel',
 'Рестораны и бары': 'Restaurants and bars',
 'Фастфуд': 'Fast food',
 'Аптеки': 'Pharmacies',
 'Платные дороги': 'Toll roads',
 'Такси': 'Taxi',
 'Общественный транспорт': 'Public transport',
 'Автосервис и запчасти': 'Auto service and parts',
 'ЖКХ': 'Utilities',
 'Связь': 'Telecom',
 'Цифровые сервисы и ТВ': 'Digital services and TV',
 'Дом и ремонт': 'Home and renovation',
 'Электроника': 'Electronics',
 'Одежда и обувь': 'Clothing and footwear',
 'Красота и уход': 'Beauty and personal care',
 'Здоровье и медицина': 'Health and medical care',
 'Развлечения': 'Entertainment',
 'Хобби, книги и спорт': 'Hobbies, books and sports',
 'Путешествия': 'Travel',
 'Прочее': 'Other',
 'Не участвует в кэшбеке': 'Excluded from cashback'}
MONTHS_RU = {"01":"янв.","02":"фев.","03":"мар.","04":"апр.","05":"май","06":"июн.","07":"июл.","08":"авг.","09":"сен.","10":"окт.","11":"ноя.","12":"дек."}
MONTHS_EN = {"01":"Jan","02":"Feb","03":"Mar","04":"Apr","05":"May","06":"Jun","07":"Jul","08":"Aug","09":"Sep","10":"Oct","11":"Nov","12":"Dec"}


def translate(value, language="ru"):
    if not isinstance(value, str):
        return value
    if language == "en":
        return CATEGORY_EN.get(value, value)
    if value in RU:
        return RU[value]
    if value.startswith("Seg "):
        return re.sub(r"^Seg (\d+):", r"Сегмент \1:", value)
    if value.startswith("• "):
        return "• " + translate(value[2:], language)
    patterns = [
        (r"Customer (\d+)", lambda m: f"Клиент {m[1]}"),
        (r"Selected customer: (\d+)\. Use the list or the Select button in a row to change the customer\.", lambda m: f"Выбран клиент: {m[1]}. Чтобы сменить клиента, используйте список или кнопку «Выбрать» в строке."),
        (r"The scenario uses ([\d.]+)% of the quarter budget", lambda m: f"Сценарий использует {m[1]}% квартального бюджета"),
        (r"(.+) free\. Scenario limit: (.+)\.", lambda m: f"Свободно {m[1]}. Лимит сценария: {m[2]}."),
        (r"Official cap (.+) = 0\.25% × 3 × monthly eligible organic spend\. Forecast cashback payout is a separate quantity\.", lambda m: f"Официальный лимит {m[1]} = 0,25% × 3 × среднемесячные органические траты в доступных категориях. Прогноз выплаты кэшбэка — отдельный показатель."),
        (r"\*\*Annual income snapshot:\*\* (.+)", lambda m: f"**Годовой доход из профиля:** {m[1]}"),
        (r"(.+) · (.+) group · approximate age (.+)", lambda m: f"{m[1]} · {translate(m[2], language)} · примерный возраст {m[3]}"),
        (r"(.+) · (.+) · quarter totals below", lambda m: f"{translate(m[1], language)} · {m[2]} · ниже итоги за квартал"),
        (r"\*\*Architecture in progress:\*\* (.+)", lambda m: f"**Разрабатываемая архитектура:** {m[1]}"),
        (r"Primary target: (.+)", lambda m: f"Основной целевой признак: {m[1]}"),
        (r"([\d,]+) transactions have error flags\.", lambda m: f"Транзакций с признаками ошибки: {m[1]}."),
        (r"([\d,]+) customers have no organic positive purchase history\.", lambda m: f"Клиентов без истории органических положительных покупок: {m[1]}."),
        (r"([\d,]+) customer has no transaction history at all\.", lambda m: f"Клиентов без какой-либо истории транзакций: {m[1]}."),
        (r"API schema (.+) · scoring version (.+)", lambda m: f"Схема API {m[1]} · версия расчёта {m[2]}"),
        (r"lag ([123]): unavailable stays missing", lambda m: f"Лаг {m[1]}: недоступное значение остаётся пропуском"),
        (r"lag ([123]): observed stays observed", lambda m: f"Лаг {m[1]}: наблюдаемое значение сохраняется"),
        (r"At ([\d.]+)% cashback, estimated spending is (.+) ₽ per month, compared with (.+) ₽ at zero cashback\. Chosen for added spending relative to budget use, within the category and allowance limits\.", lambda m: f"При кэшбэке {m[1]}% прогноз трат — {m[2]} ₽ в месяц против {m[3]} ₽ без кэшбэка. Предложение выбрано по приросту трат относительно бюджета с соблюдением лимитов."),
    ]
    for pattern, render in patterns:
        match = re.fullmatch(pattern, value)
        if match:
            return render(match)
    for prefix, translated in {
        "The planning data could not be loaded.":"Не удалось загрузить данные плана.",
        "The customer cohort could not be loaded.":"Не удалось загрузить список клиентов.",
        "Customer details could not be loaded.":"Не удалось загрузить профиль клиента.",
        "Prediction failed.":"Не удалось выполнить прогноз.",
    }.items():
        if value.startswith(prefix):
            detail = value[len(prefix):].strip()
            localized_detail = translate(detail, language)
            return translated + (" " + localized_detail if localized_detail != detail else " Проверьте настройки подключения и повторите попытку.")
    return value


def month_label(value, language="ru"):
    if isinstance(value, str) and re.fullmatch(r"20\d\d-\d\d", value):
        year, month = value.split("-")
        return f"{(MONTHS_RU if language == 'ru' else MONTHS_EN)[month]} {year}"
    return value


def display_frame(frame, language="ru"):
    if not isinstance(frame, pd.DataFrame):
        return frame
    frame = frame.copy()
    for column in frame:
        if pd.api.types.is_bool_dtype(frame[column]):
            frame[column] = frame[column].map({True: "Да" if language == "ru" else "Yes", False:"Нет" if language == "ru" else "No"})
        elif frame[column].dtype == object or pd.api.types.is_string_dtype(frame[column]):
            frame[column] = frame[column].map(lambda value: translate(value, language))
    return frame.rename(columns=lambda value: translate(value, language))

RU.update({
    "Verified customer holdout: excluded from fitting and early stopping.": "Проверенная отложенная группа: не участвовала в обучении и ранней остановке.",
    "Customer belongs to the verified customer-level holdout and was excluded from both model fitting and early stopping.": "Клиент входит в проверенную отложенную группу и полностью исключён из обучения модели и ранней остановки.",
    "Customer was used to train the API model. This is a known-customer preview, not an unseen-customer evaluation.": "Клиент участвовал в обучении API-модели. Это расчёт для известного клиента, а не проверка на новом клиенте.",
    "The original temporal evaluation holds out months, not customer identities. Its exported models remain preserved.": "Исходная проверка откладывает будущие месяцы, а не клиентов. Исходные модели сохранены.",
    "The API model additionally excludes 307 real source customers from fitting and early stopping; these populate the unseen-customer table.": "API-модель дополнительно исключает 307 реальных клиентов из обучения и ранней остановки; они показаны в таблице новых для модели клиентов.",
    "Known-customer and unseen-customer August–September test metrics are reported separately.": "Метрики за август–сентябрь показаны отдельно для знакомых и новых для модели клиентов.",
    "The API model uses a customer-level holdout excluded from fitting and early stopping. Unseen customer IDs come from the verified bundle manifest.": "API-модель использует отложенную группу клиентов, исключённую из обучения и ранней остановки. Список проверяется по манифесту модели.",
})

RU.update({
    "Held-out test period": "Тестовая выборка — август–сентябрь",
    "Original test split: August–September 2025; 67,540 observations excluded from fitting and early stopping.": "Исходная тестовая выборка: август–сентябрь 2025 · 67 540 наблюдений не участвовали в обучении и ранней остановке.",
    "Customer has training-period observations and separate held-out test observations from August–September 2025. The test rows were not used for fitting or early stopping.": "У клиента есть наблюдения периода обучения и отдельные тестовые наблюдения за август–сентябрь 2025. Тестовые строки не использовались для обучения и ранней остановки.",
    "The original notebook temporal split is used. Test rows are unseen observations; customer IDs can also appear in the training period.": "Используется исходный временной сплит ноутбука. Тестовые наблюдения отложены; ID клиента может также встречаться в периоде обучения.",
})

RU.update({
    "Compare available cashback rates": "Сравнение доступных ставок кэшбэка",
    "Cashback category": "Категория кэшбэка",
    "Recommended": "Рекомендуется", "Selection": "Выбор", "Yes": "Да", "No": "Нет",
    "Within individual allowance": "В пределах индивидуального лимита",
    "All allowed rates are scored by the original model. The recommended rate maximizes the colleague's optimizer objective; higher spending alone does not imply higher profit.": "Исходная модель рассчитывает все разрешённые ставки. Рекомендация максимизирует целевую функцию оптимизатора коллеги: рост трат сам по себе не означает рост прибыли.",
})
