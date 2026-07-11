import time, pandas as pd, re, requests, sqlalchemy, numpy as np, getpass, platform, telebot, mysql, mysql.connector, threading
from sqlalchemy import create_engine
from mysql.connector import Error
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from dotenv import dotenv_values
from mysql.connector import Error
from fast_bitrix24 import Bitrix
import os
from dotenv import load_dotenv

# Паттерны
load_dotenv()
engine = create_engine(os.getenv("DB_URL"))
bitra = Bitrix(os.getenv("BITRIX_WEBHOOK"))
bot = telebot.TeleBot(os.getenv("TELEGRAM_TOKEN"))
chat_id = os.getenv("CHAT_ID")
date = datetime.now().strftime('%d.%m.%y %H.%M.%S')                                                                      # Текущая дата
tittles = bitra.get_all('crm.lead.fields')                                                                               # Получение описания заголовков
re_1 = r'[^0-9,.:/]'                                                                                                     # Регулярное выражение для отсева букв
re_2 = r'[^0-9]'                                                                                                         # Регулярное выражение для отсева знаков
lock = threading.Lock()                                                                                                  # Локер процессов

def SendTelegram(status):
	# Получение информации о компьютере
	UserName = getpass.getuser()                                                                                         # Имя пользователя (обычно оно User - не информативно)
	CompName = platform.node()                                                                                           # Имя компьютера
	if status == "try": # Если связь с телегой установлена
		bot.send_message(chat_id, date+" пользователь "+UserName+" ("+CompName+") успешно воспользовался скриптом для построения сквозной аналитики по лидам") # Отправка сообщения
	elif status == "except1": # Если нет подключения к SQL серверу
		bot.send_message(chat_id, "ERROR: " + date+" пользователь "+UserName+" ("+CompName+") неудачно запустил скрипт для построения сквозной аналитики по лидам - не подключил VPN") # Отправка сообщения
	elif status == "except2": # Если хз-ошибка
		bot.send_message(chat_id, "ERROR: " + date+" пользователь "+UserName+" ("+CompName+") неудачно запустил скрипт для построения сквозной аналитики по лидам - сбой в процессе отработки кода") # Отправка сообщения
def Input_lag():
	global date_start, date_end
	lock.acquire()
	while True:
		try:
			date_start = input("Введите дату выпуска в формате dd.mm.yy:\n")
			date_start = pd.to_datetime(datetime.strptime(date_start, '%d.%m.%y'))
			#date_start = pd.to_datetime(parser.parse(date_start).date())
			print("Начальная дата: " + str(date_start))
			break
		except: print("Введённый параметр не соответствует допустимому формату даты - попробуйте написать дату по другому")
	while True:
		try:
			date_end = input("Теперь введите конечную дату (обратите внимание, что по умолчанию дате присвоится время 00:00:00, т.е. если вы хотите посчитать, например, до 10.10.24 ВКЛЮЧИТЕЛЬНО, то следует написать 11.10.24):\n")
			date_end = pd.to_datetime(datetime.strptime(date_end, '%d.%m.%y'))
			#date_end = pd.to_datetime(parser.parse(date_end).date())
			if date_end < date_start: print("Конечная дата меньше начальной, так быть не должно, попробуйте снова"); continue
			print("Конечная дата: " + str(date_end)); break
		except: print("Введённый параметр не соответствует допустимому формату даты - попробуйте написать дату по другому")
	print("Все опциональные параментры введены пользователем. Ожидаем дозагрузки данных и начала расчёта...")
	lock.release()
def C_search(x):
	global C_form
	new_str_STO = pd.DataFrame(); new_str_MAG = pd.DataFrame(); min_sell = pd.DataFrame(); dfCoeff = pd.DataFrame()
	next_form = FORMS.loc[((FORMS['Номер телефона'] == x['Номер телефона']) & (FORMS['Дата'] > x['Дата']))]
	next_form = next_form[next_form['Дата'] == next_form['Дата'].min()].drop_duplicates()
	if next_form.empty == True: new_str_STO = dfSQLstoF.loc[((dfSQLstoF['Дата'] >= x['Дата']) & (dfSQLstoF['Дата'] < (x['Дата'] + timedelta(days=30))) & (dfSQLstoF['Номер телефона'] == x['Номер телефона']))] # Формат для сегодняшней даты np.datetime64(datetime.now())
	else: new_str_STO = dfSQLstoF.loc[((dfSQLstoF['Дата'] >= x['Дата']) & (dfSQLstoF['Дата'] < next_form.iloc[0]['Дата']) & (dfSQLstoF['Номер телефона'] == x['Номер телефона']))] # Формат для сегодняшней даты np.datetime64(datetime.now())
	if next_form.empty == True: new_str_MAG = dfSQLmagF.loc[((dfSQLmagF['Дата'] >= x['Дата']) & (dfSQLmagF['Дата'] < (x['Дата'] + timedelta(days=30))) & (dfSQLmagF['Номер телефона'] == x['Номер телефона']))] # Формат для сегодняшней даты np.datetime64(datetime.now())
	else: new_str_MAG = dfSQLmagF.loc[((dfSQLmagF['Дата'] >= x['Дата']) & (dfSQLmagF['Дата'] < next_form.iloc[0]['Дата']) & (dfSQLmagF['Номер телефона'] == x['Номер телефона']))] # Формат для сегодняшней даты np.datetime64(datetime.now())

	forms = pd.concat([new_str_STO, new_str_MAG])
	min_sell = forms[forms['Дата'] == forms['Дата'].min()].drop_duplicates()
	if not min_sell.empty:                                                                                               # Проверяем является ли минимальная дата + 12 часов меньше, чем следующая заявка
		try:
			if next_form.iloc[0]['Дата'] < min_sell.iloc[0]['Дата'] + timedelta(hours=12):
				new_str_STO = new_str_STO.loc[((new_str_STO['Дата'] >= min_sell.iloc[0]['Дата']) & (new_str_STO['Дата'] < (next_form.iloc[0]['Дата'])))]
				new_str_MAG = new_str_MAG.loc[((new_str_MAG['Дата'] >= min_sell.iloc[0]['Дата']) & (new_str_MAG['Дата'] < (next_form.iloc[0]['Дата'])))]
			else:
				new_str_STO = new_str_STO.loc[((new_str_STO['Дата'] >= min_sell.iloc[0]['Дата']) & (new_str_STO['Дата'] < (min_sell.iloc[0]['Дата'] + timedelta(hours=12))))]
				new_str_MAG = new_str_MAG.loc[((new_str_MAG['Дата'] >= min_sell.iloc[0]['Дата']) & (new_str_MAG['Дата'] < (min_sell.iloc[0]['Дата'] + timedelta(hours=12))))]
		except:
			new_str_STO = new_str_STO.loc[((new_str_STO['Дата'] >= min_sell.iloc[0]['Дата']) & (new_str_STO['Дата'] < (min_sell.iloc[0]['Дата'] + timedelta(hours=12))))]
			new_str_MAG = new_str_MAG.loc[((new_str_MAG['Дата'] >= min_sell.iloc[0]['Дата']) & (new_str_MAG['Дата'] < (min_sell.iloc[0]['Дата'] + timedelta(hours=12))))]
		First_date = min_sell.iloc[0]['Дата']                                                                            # Первая дата покупки
		STO_count = new_str_STO['Сумма'].count()                                                                         # Чеки СТО
		STO_sum = new_str_STO['Сумма'].sum()                                                                             # Выручка СТО
		MAG_count = new_str_MAG['Сумма'].count()                                                                         # Чеки розницы
		MAG_sum = new_str_MAG['Сумма'].sum()                                                                             # Выручка розницы
		ALL_count = STO_count + MAG_count                                                                                # Все чеки
		ALL_sum = STO_sum + MAG_sum                                                                                      # Вся выручка
		dfCoeff = pd.DataFrame({
			'Первая дата покупки': First_date,
			'Год первой покупки': First_date.year,
			'Месяц первой покупки': First_date.month,
			'Чеки СТО': STO_count,
			'Выручка СТО': STO_sum,
			'Чеки розницы': MAG_count,
			'Выручка розницы': MAG_sum,
			'Все чеки': ALL_count,
			'Вся выручка': ALL_sum,
		}, index=[0])
	else:
		dfCoeff = pd.DataFrame({
			'Первая дата покупки': 0,
			'Год первой покупки': 0,
			'Месяц первой покупки': 0,
			'Чеки СТО': 0,
			'Выручка СТО': 0,
			'Чеки розницы': 0,
			'Выручка розницы': 0,
			'Все чеки': 0,
			'Вся выручка': 0,
		}, index=[0])
	#except Error as e: print(f"The error '{e}' occurred")
	C_form = pd.concat([C_form, dfCoeff])
	return C_form
def get_leed(leed):
	global C_form, LEED_request, dfSQLmagF, dfSQLstoF
	C_form = pd.DataFrame(); LEED_request = pd.DataFrame(columns=['ID заявки'])
	print(leed)
	FORMSGroup = leed.drop_duplicates(['Номер телефона']); Numbers_list = FORMSGroup['Номер телефона'].tolist()          # Получение списка из номеров телефонов базы
	dfSQLmagF = dfSQLmag.loc[dfSQLmag['Номер телефона'].isin(list(filter(None, Numbers_list)))]                          # Обрезка баз по номерам телефона
	dfSQLstoF = dfSQLsto.loc[dfSQLsto['Номер телефона'].isin(list(filter(None, Numbers_list)))]                          # Обрезка баз по номерам телефона
	simple_1C = leed.apply(lambda row: C_search(row), axis=1)                                                            # Сквозной поиск в 1C
	print(C_form)
	C_form = C_form[['Первая дата покупки', 'Год первой покупки', 'Месяц первой покупки', 'Чеки СТО', 'Выручка СТО', 'Чеки розницы','Выручка розницы', 'Все чеки', 'Вся выручка']]
	C_form.columns = ['Первая дата покупки', 'Год первой покупки', 'Месяц первой покупки', 'Чеки СТО', 'Выручка СТО', 'Чеки розницы','Выручка розницы', 'Все чеки', 'Вся выручка']
	leed.reset_index(inplace=True, drop=True)                                                                            # Сброс индексов для конкатенации
	C_form.reset_index(inplace=True, drop=True)                                                                          # Сброс индексов для конкатенации
	LEED_request = pd.concat([leed, C_form], axis=1)                                                                # Конкатенация массивов с заявками bitrix
	return LEED_request
def DataConcat(lists, datefirst, datelast):
	DataLeads = pd.DataFrame(bitra.get_all('crm.lead.list', params={'select': ['ID'], 'filter': {'>DATE_CREATE': str(datefirst), '<DATE_CREATE': str(datelast)}})) # Создание фрейма данных
	for col in list(lists):                                                                                              # Вводные для progress bar и запуск цикла по excel файлам
		Colomn = pd.DataFrame(bitra.get_all('crm.lead.list', params={'select': ['ID', col], 'filter': {'>DATE_CREATE': datefirst, '<DATE_CREATE': datelast}}))
		DataLeads = DataLeads.merge(Colomn, on='ID')                                                                     # Объединение нескольких excel файлов в один фрейм
	DataLeads = DataLeads.reset_index(drop=True).sort_values(by=['ID'], ascending=False)                                 # Сброс индексов и сортировка по ID
	return DataLeads
def ContactID(ID):                                                                                                       # Получение расширенного списка полей для лида
	try: contact = pd.DataFrame(bitra.get_by_ID('crm.contact.get', [ID]))[ID]['PHONE']; return contact
	except:	pass
def BitrixFrame(datefirst, datelast):  # Получение данных из Bitrix24

	# Создание словарей для заголовков Bitrix24
	SQLSelect1 = "SELECT `Адрес bitrix24`, `Принадлежность` FROM phone_list"; dfSQL1 = pd.read_sql(SQLSelect1, engine)   # Создание фрейма данных по SQL запросу
	SQLSelect2 = "SELECT `Адрес bitrix24`, `Тип объекта` FROM phone_list"; dfSQL2 = pd.read_sql(SQLSelect2, engine)      # Создание фрейма данных по SQL запросу
	SQLSelect3 = "SELECT `Адрес bitrix24`, `Компания` FROM phone_list"; dfSQL3 = pd.read_sql(SQLSelect3, engine)         # Создание фрейма данных по SQL запросу
	SQLSelect4 = "SELECT `Адрес bitrix24`, `Код` FROM phone_list"; dfSQL4 = pd.read_sql(SQLSelect4, engine)              # Создание фрейма данных по SQL запросу
	SQLSelect5 = "SELECT `Адрес bitrix24`, `Регион` FROM phone_list"; dfSQL5 = pd.read_sql(SQLSelect5, engine)           # Создание фрейма данных по SQL запросу
	SQLSelect6 = "SELECT `Адрес bitrix24`, `Город` FROM phone_list"; dfSQL6 = pd.read_sql(SQLSelect6, engine)            # Создание фрейма данных по SQL запросу
	dict_2 = dict((tit['ID'], tit['VALUE']) for tit in tittles['UF_CRM_62BB26C4BF3FA']['items'])                         # Словарь для поля 'адресат СПБ'
	dict_3 = dict((tit['ID'], tit['VALUE']) for tit in tittles['UF_CRM_62BB730993636']['items'])                         # Словарь для поля 'адресат МСК'
	dict_4 = dict((tit['ID'], tit['VALUE']) for tit in tittles['UF_CRM_62BB73099D392']['items'])                         # Словарь для поля 'адрес СПБ'
	dict_5 = dict((tit['ID'], tit['VALUE']) for tit in tittles['UF_CRM_62BB7309A9956']['items'])                         # Словарь для поля 'адрес МСК'
	dict_8 = {'UC_1LH0GX': 'Интернет магазин', '1': 'Звонок исходящий (обзвоны)', 'UC_3QWZ01': 'Мобильное Приложение', 'WEB': 'Заявка через сайт', 'WEBFORM': 'Заявка по вебформе'}
	dict_9 = {'Сервис (СТО)': 'СТО', 'Запчасти': 'Розница', 'Отдел контроля качества': 'Офис', 'МКЦ': 'МКЦ', 'Офис': 'Офис', 'Автосалон': 'СТО'}
	dict_10 = dict(dfSQL1.values); dict_13 = dict(dfSQL4.values); dict_14 = dict(dfSQL5.values); dict_15 = dict(dfSQL6.values)
	DataLeads = DataConcat(['CONTACT_ID', 'TITLE', 'SOURCE_ID', 'DATE_CREATE', 'UF_CRM_62BB26C4BF3FA', 'UF_CRM_62BB730993636', 'UF_CRM_62BB73099D392', 'UF_CRM_62BB7309A9956', 'UF_CRM_62BD46369D255', 'PHONE', 'UF_CRM_62D90925AB808'], datefirst, datelast)
	DataLeads['UF_CRM_62BB26C4BF3FA'] = DataLeads['UF_CRM_62BB26C4BF3FA'].replace(dict_2)                                # Присвоение значений для ID по словарю
	DataLeads['UF_CRM_62BB730993636'] = DataLeads['UF_CRM_62BB730993636'].replace(dict_3)                                # Присвоение значений для ID по словарю
	DataLeads['UF_CRM_62BB73099D392'] = DataLeads['UF_CRM_62BB73099D392'].replace(dict_4)                                # Присвоение значений для ID по словарю
	DataLeads['UF_CRM_62BB7309A9956'] = DataLeads['UF_CRM_62BB7309A9956'].replace(dict_5)                                # Присвоение значений для ID по словарю
	DataLeads['SOURCE_ID'] = DataLeads['SOURCE_ID'].replace(dict_8)                                                      # Присвоение значений для ID по словарю
	try: DataLeads['PHONE'] = DataLeads['PHONE'].apply(lambda x: re.sub(re_2, '', str(list(x)[0]['VALUE']))[-10:] if isinstance(x, list) else x) # Чистка поля с номером телефона
	except: pass
	DataLeads['Номер телефона'] = DataLeads['TITLE'].apply(lambda x: re.sub(re_2, '', str(x))[-10:] if 'звонок' in x else np.nan) # Чистка поля с номером телефона (с чего звонили)
	DataLeads['UF_CRM_62D90925AB808'] = DataLeads['UF_CRM_62D90925AB808'].apply(lambda x: re.sub(re_2, '', str(x))[-10:]) # Чистка поля с номером телефона (по заявке VK)
	DataLeads['Заполненная форма'] = DataLeads['TITLE'].apply(lambda x: '' if 'звонок' in x else ('' if 'Лид' in x else x)) # Чистка поля с формами
	DataLeads['Номер телефона по ID'] = np.where(DataLeads['TITLE'].str.contains('Лид', na=False), DataLeads['CONTACT_ID'], '') # Отбор значений со словом "Лид" в TITLE
	DataLeads['Номер телефона по ID'] = DataLeads['Номер телефона по ID'].apply(lambda x: ContactID(x) if x else np.nan) # Добавление столбца с циклом поиска телефона по ID
	DataLeads['Номер телефона по ID'] = DataLeads['Номер телефона по ID'].apply(lambda x: re.sub(re_2, '', str(list(x)[0]['VALUE']))[-10:] if isinstance(x, list) else x) # Чистка поля с номером телефона
	DataLeads['DATE_CREATE'] = pd.to_datetime(DataLeads['DATE_CREATE'])
	DataLeads['DATE_CREATE'] = DataLeads['DATE_CREATE'].dt.tz_localize(None)
	DataLeads['Направление'] = DataLeads[['UF_CRM_62BB26C4BF3FA', 'UF_CRM_62BB730993636']].bfill(axis=1).iloc[:, 0]
	DataLeads['Направление'] = DataLeads['Направление'].replace(dict_9)                                                  # Присвоение значений направлений для ID по словарю
	DataLeads['Адрес подразделения'] = DataLeads[['UF_CRM_62BB73099D392', 'UF_CRM_62BB7309A9956']].bfill(axis=1).iloc[:, 0]
	DataLeads['Принадлежность'] = DataLeads['Адрес подразделения'].replace(dict_10)                                      # Присвоение значений адресов для ID по словарю
	DataLeads['Код'] = DataLeads['Адрес подразделения'].replace(dict_13)                                                 # Присвоение значений адресов для ID по словарю
	DataLeads['Регион'] = DataLeads['Адрес подразделения'].replace(dict_14)                                              # Присвоение значений адресов для ID по словарю
	DataLeads['Город'] = DataLeads['Адрес подразделения'].replace(dict_15)                                               # Присвоение значений адресов для ID по словарю
	DataLeads['СПБ'] = DataLeads['UF_CRM_62BB26C4BF3FA'].apply(lambda x: np.nan if pd.isnull(x) else 'СПб')              # Чистка поля с номером телефона (куда звонили)
	DataLeads['МСК'] = DataLeads['UF_CRM_62BB730993636'].apply(lambda x: np.nan if pd.isnull(x) else 'МСК')              # Чистка поля с номером телефона (куда звонили)
	DataLeads['Район'] = DataLeads[['СПБ', 'МСК']].bfill(axis=1).iloc[:, 0]
	try: DataLeads['Телефон'] = DataLeads[['PHONE', 'Номер телефона', 'Номер телефона по ID', 'UF_CRM_62D90925AB808']].bfill(axis=1).iloc[:, 0]
	except:	DataLeads['Телефон'] = DataLeads[['Номер телефона', 'Номер телефона по ID', 'UF_CRM_62D90925AB808']].bfill(axis=1).iloc[:, 0]

	DataLeads['Год лида'] = pd.to_datetime(DataLeads['DATE_CREATE']).dt.year
	DataLeads['Месяц лида'] = pd.to_datetime(DataLeads['DATE_CREATE']).dt.month
	#searchfor = ['china-parts.ru', 'Китаяна']
	DataLeads['Бизнес'] = DataLeads['Заполненная форма'].apply(lambda x: 'Китаяна' if (('china-parts.ru' in x) or ('Китаяна' in x)) else 'Кореана') # .contains('|'.join(searchfor))

	DataLeads = DataLeads[['Телефон', 'DATE_CREATE', 'Год лида', 'Месяц лида', 'Бизнес', 'SOURCE_ID', 'Заполненная форма', 'Направление', 'Принадлежность', 'Код', 'Адрес подразделения', 'Район', 'Регион', 'Город', 'UF_CRM_62BD46369D255']]
	DataLeads.columns = ['Номер телефона', 'Дата', 'Год лида', 'Месяц лида', 'Бизнес', 'Тип источника', 'Заполненная форма', 'Направление', 'ТТ', 'Код', 'Адрес подразделения', 'Район', 'Регион', 'Город', 'Номер заявки в 1С']
	DataLeads = DataLeads.loc[(DataLeads['Тип источника'] != 'CALL')]                                                    # Обрезаем базу bitrix
	return DataLeads

Input_lag()
try:
	bitrix_form = pd.DataFrame()
	lightquery_1 = "SELECT `Дата`, `Код`, `НомерТелефона`, `ТТ`, `Сумма`, `Прибыль` FROM sales_parts"                    # SQL запрос в базу РОЗНИЦЫ
	lightquery_2 = "SELECT `Дата`, `Код`, `НомерТелефона`, `ТТ`, `Сумма`, `Прибыль` FROM sales_sto"                      # SQL запрос в базу СТО
	dfSQLmag = pd.read_sql(lightquery_1, engine); dfSQLmag['НомерТелефона'] = dfSQLmag['НомерТелефона'].apply(lambda x: re.sub(re_1, '', str(x))); dfSQLmag.rename(columns={'НомерТелефона': 'Номер телефона'}, inplace=True); print("База розницы загружена") # Чтение MySQL РОЗНИЦЫ, получение dataframe
	dfSQLsto = pd.read_sql(lightquery_2, engine); dfSQLsto['НомерТелефона'] = dfSQLsto['НомерТелефона'].apply(lambda x: re.sub(re_1, '', str(x))); dfSQLsto.rename(columns={'НомерТелефона': 'Номер телефона'}, inplace=True); print("База СТО загружена") # Чтение MySQL СТО, получение dataframe
	#lock.acquire();	print("Все данные получены, начинаю вычисления")                                                 # Ожидаем ввода данных пользователем
	DataListFirst = pd.date_range(min(date_start, date_end), max(date_start, date_end)).strftime('%Y-%m-%dT%H:%M:%S').tolist() # Создание списка дат
	DataListLast = pd.date_range(min((date_start + timedelta(days=1)), (date_end + timedelta(days=1))), max((date_start), (date_end))).strftime('%Y-%m-%dT%H:%M:%S').tolist()
	print(DataListFirst)
	print(DataListLast)
except: print("Не могу подключится к SQL серверу или не заполнены необходимые поля. Проверьте подключение к VPN и перезапустите приложение"); SendTelegram("except1")
# Запуск цикла парсинга bitrix24
for datefirst, datelast in zip(DataListFirst, DataListLast):
	print("Выбранный диапазон дат: " + str(datefirst) + ", " + str(datelast))
	try:
		FORMS = BitrixFrame(datefirst, datelast)
		REQUEST = get_leed(FORMS)
		bitrix_form = pd.concat([bitrix_form, REQUEST])  # Конкатенация массивов с заявками bitrix
	except: pass
	#except Exception as e: print(f'Произошла ошибка: {e}')
	#except: print("Непредвиденный сбой в процессе работы. Смените вводные параметры или обратитесь к криворукому аналитику, что это написал"); SendTelegram("except2")
bitrix_form = bitrix_form.dropna(subset=['Год лида'])
bitrix_form = bitrix_form.replace(0, np.nan)
bitrix_form_dont = bitrix_form.loc[(bitrix_form['Направление'] == 'СТО') | (bitrix_form['Направление'] == 'Розница')]
bitrix_form_leads = bitrix_form.groupby(['Год лида', 'Месяц лида', 'Бизнес', 'Направление', 'Район']).agg({'Номер телефона': ['count'], 'Выручка СТО': ['count', 'sum'], 'Выручка розницы': ['count', 'sum'], 'Вся выручка': ['count', 'sum']})
bitrix_form_group = bitrix_form.groupby(['Год лида', 'Месяц лида']).agg({'Номер телефона': ['count'], 'Выручка СТО': ['count', 'sum'], 'Выручка розницы': ['count', 'sum'], 'Вся выручка': ['count', 'sum']})
bitrix_form_dont_group = bitrix_form_dont.groupby(['Год лида', 'Месяц лида', 'Бизнес', 'Направление', 'Район']).agg({'Номер телефона': ['count'], 'Выручка СТО': ['count', 'sum'], 'Выручка розницы': ['count', 'sum'], 'Вся выручка': ['count', 'sum']})

with pd.ExcelWriter(path="Лиды - " + str(datetime.now().strftime('%d.%m')) + ' время - ' + str(datetime.now().strftime('%H-%M-%S')) + '.xlsx') as writer:
	bitrix_form.to_excel(writer, sheet_name='Сквозной анализ по лидам', index=False)                                     # Запись листа в excel файл
	bitrix_form_group.to_excel(writer, sheet_name='Группировка по периодам')                                             # Запись листа в excel файл
	bitrix_form_leads.to_excel(writer, sheet_name='Группировка с декомпозицией')                                         # Запись листа в excel файл
	bitrix_form_dont_group.to_excel(writer, sheet_name='Группировка по действительным')                                  # Запись листа в excel файл
print("Скрипт завершил в работу: в директории должен появиться excel файл"); SendTelegram("try")

# Битра не может в многопоточность или я не могу?
#Input = threading.Thread(name = "Input_lag", target = Input_lag); Input.start()                                          # Запуск потока ввода пользовательских параметров
#Function = threading.Thread(name = "SQL", target = Main_start); Function.start()                                         # Запуск основной функции