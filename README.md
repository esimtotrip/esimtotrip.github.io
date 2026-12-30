# eSIMtoTrip · Каталог тарифов, исследования и открытые данные

[Каталог на русском](https://esimtotrip.github.io/) · [English catalog](https://esimtotrip.github.io/en/) · [eSIMtoTrip](https://esimtotrip.com/)

В каталоге можно найти страну по названию, коду или городу, указать минимальный срок и сравнить цены за 1, 3, 5, 10 и 20 ГБ. Название направления и цена ведут к источникам на eSIMtoTrip. Кнопка «Все» открывает тарифы с фильтрами по объёму и покрытию. В [отчёте за декабрь 2026](https://esimtotrip.github.io/2026-12/) сравниваются местные пакеты на 30 дней в 187 странах.

## Какие цены видит читатель

Обе страницы содержат статическую таблицу по [срезу от 30 декабря](https://github.com/esimtotrip/travel-esim-prices/tree/v2026.12.30-083102). На странице 233 направления. Сначала видны 15 направлений с главной eSIMtoTrip, остальные доступны через поиск и кнопки под таблицей. Без JavaScript видны все строки.

Браузер загружает локальный архив для подробного просмотра и запрашивает [текущие цены](https://esimtotrip.com/feeds/esim-prices.json). Если совместимая выгрузка доступна, обновляет цены, число тарифов и время в UTC. При ошибке, устаревшем ответе или новом составе направлений сохраняет архивные значения с предупреждением. Смена цен в каталоге не меняет отчёт за декабрь или выпуски с DOI.

Для каждой страны считаем минимум среди всех пакетов с её кодом в `coverage_codes`. Для регионов и мира группируем по основному направлению. При равной цене выбираем более долгий срок, затем местный пакет. Для безлимитных тарифов сравниваем суточную ставку. Один и тот же тариф может работать в нескольких странах, поэтому числа из строк не складываются.

## Архивные выпуски

| Набор | Версия на GitHub | Zenodo | Таблицы |
|---|---|---| --- |
| Сценарии расхода интернета в поездке | [1.0.0](https://github.com/esimtotrip/research/tree/001-v1.0.0/001-mobile-data-consumption) | [10.5281/zenodo.25793377](https://zenodo.org/records/25793377) | [Hugging Face](https://huggingface.co/datasets/esimtotrip/travel-mobile-data-consumption) · [Kaggle](https://www.kaggle.com/datasets/esimtotrip/mobile-data-consumption-while-travelling) |
| Розничные цены eSIMtoTrip | [2026.12.30-083102](https://github.com/esimtotrip/travel-esim-prices/tree/v2026.12.30-083102) | [10.5281/zenodo.25793458](https://zenodo.org/records/25793458) | [Hugging Face](https://huggingface.co/datasets/esimtotrip/travel-esim-prices) · [Kaggle](https://www.kaggle.com/datasets/esimtotrip/travel-esim-retail-prices-by-destination) |
| [Заказы, пополнения и сроки выдачи eSIM](https://esimtotrip.github.io/#orders) | [2026.12.30-183512](https://github.com/esimtotrip/travel-esim-orders/tree/v2026.12.30-183512) | [10.5281/zenodo.25804935](https://zenodo.org/records/25804935) | [Hugging Face](https://huggingface.co/datasets/esimtotrip/travel-esim-orders) · [Kaggle](https://www.kaggle.com/datasets/esimtotrip/travel-esim-orders-top-ups-and-delivery-times) |

Каталог содержит ссылки на файлы конкретных выпусков. Цены относятся к ассортименту eSIMtoTrip на дату выгрузки. Сценарии получены расчётом.

С 8 сентября по 30 декабря 2026 года eSIMtoTrip выполнил 761 заказ, включая 82 пополнения, и выдал 704 eSIM. Заказ на несколько карт учитывается один раз. На 30 декабря выдачи сверены до 21:35 МСК, пополнения до 21:08 МСК. Для воспроизведения этого среза при сборке используется [архивная сводка](assets/orders.json). [Статистика на сайте](https://esimtotrip.com/data#statistics) и [текущий JSON](https://esimtotrip.com/esimtotrip-orders.json) обновляются отдельно.

## Обновление

Сборка и тесты работают без сети на Python 3.9 или новее со стандартной библиотекой. Шаблоны находятся в [build.py](build.py), [catalog.py](catalog.py) и [monthly.py](monthly.py). [Справочник](destinations.json) хранит переводы, адреса, поисковые названия и позиции `orderTop` из [каталога направлений](https://esimtotrip.com/api/backend/destinations). Сжатая копия [выпуска JSON](assets/prices.json.gz) проверяется по SHA-256 исходного файла из [SHA256SUMS](https://github.com/esimtotrip/travel-esim-prices/blob/v2026.12.30-083102/SHA256SUMS).

```sh
python3 build.py
python3 -m unittest
python3 -m http.server 8080 --bind 127.0.0.1
```

При новом выпуске обновите справочник, хеш, метаданные, ссылки на файлы и тесты. Сохраните входные данные декабрьского отчёта отдельно, если меняете базовый архив. Проверьте поиск, сортировку, ссылки и отключение внешней выгрузки на обеих языковых версиях. Добавьте сгенерированные HTML в тот же коммит, что и изменения шаблонов. GitHub Pages публикует статические файлы из корня ветки `main`.

## Источники и лицензии

Условия для данных и вычислительных скриптов описаны в [репозитории исследования](https://github.com/esimtotrip/research/blob/001-v1.0.0/LICENSE.md) и [репозитории цен](https://github.com/esimtotrip/travel-esim-prices/blob/v2026.12.30-083102/LICENSE.md). Лицензия данных — [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Шрифты [Golos Text](assets/GolosText-OFL.txt) и [Unbounded](assets/Unbounded-OFL.txt) распространяются по SIL Open Font License.
