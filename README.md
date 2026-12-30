# eSIMtoTrip · Исследования и открытые данные

[Каталог на русском](https://esimtotrip.github.io/) · [English catalog](https://esimtotrip.github.io/en/) · [eSIMtoTrip](https://esimtotrip.com/)

| Набор | Версия на GitHub | Zenodo | Таблицы |
|---|---|---| --- |
| Сценарии расхода интернета в поездке | [1.0.0](https://github.com/esimtotrip/research/tree/001-v1.0.0/001-mobile-data-consumption) | [10.5281/zenodo.25793377](https://zenodo.org/records/25793377) | [Hugging Face](https://huggingface.co/datasets/esimtotrip/travel-mobile-data-consumption) · [Kaggle](https://www.kaggle.com/datasets/esimtotrip/mobile-data-consumption-while-travelling) |
| Розничные цены eSIMtoTrip | [2026.12.30-083102](https://github.com/esimtotrip/travel-esim-prices/tree/v2026.12.30-083102) | [10.5281/zenodo.25793458](https://zenodo.org/records/25793458) | [Hugging Face](https://huggingface.co/datasets/esimtotrip/travel-esim-prices) · [Kaggle](https://www.kaggle.com/datasets/esimtotrip/travel-esim-retail-prices-by-destination) |

Каталог содержит ссылки на файлы конкретных выпусков. Цены относятся к ассортименту eSIMtoTrip на дату выгрузки. Сценарии получены расчётом.

## Обновление

Исходный шаблон и данные карточек находятся в [build.py](build.py). При смене выпуска сверьте число строк, подписи диаграмм и параметры расчёта с данными соответствующего тега. Обновите тег, дату, версии и DOI в обеих локализациях. Для сборки и локального просмотра нужны Python 3.9 или новее и стандартная библиотека.

```sh
python3 build.py
python3 -m http.server 8080 --bind 127.0.0.1
```

Проверьте обе страницы и добавьте сгенерированные `index.html` и `en/index.html` в тот же коммит, что и изменения шаблона. GitHub Pages публикует статические файлы из корня ветки `main`.

## Источники и лицензии

Условия для данных и вычислительных скриптов описаны в [репозитории исследования](https://github.com/esimtotrip/research/blob/001-v1.0.0/LICENSE.md) и [репозитории цен](https://github.com/esimtotrip/travel-esim-prices/blob/v2026.12.30-083102/LICENSE.md). Лицензия данных — [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Шрифты [Golos Text](assets/GolosText-OFL.txt) и [Unbounded](assets/Unbounded-OFL.txt) распространяются по SIL Open Font License.
