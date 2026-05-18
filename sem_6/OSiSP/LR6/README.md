# Лабораторная работа №6: Daytime клиент (RFC-867)

## Описание

Скрипт `daytime_client.sh` реализует клиент протокола Daytime (RFC-867) на языке Bash. Клиент подключается к серверу по TCP (порт 13) и получает текстовую строку с текущей датой и временем.

## Требования

- WSL / Linux
- Bash shell (версия 4.0+)
- Для метода `/dev/tcp`: утилита `timeout` (util-linux)
- Для метода `nc`: утилита `netcat`

## Использование

```bash
chmod +x daytime_client.sh

# Подключение к серверу по умолчанию (time.nist.gov:13)
./daytime_client.sh

# Указать другой сервер и порт
./daytime_client.sh -s time.nist.gov -p 13

# Указать таймаут подключения
./daytime_client.sh -t 10

# Справка
./daytime_client.sh -h
```

**Пример вывода:**
```
Connecting to time.nist.gov:13...
Server response:
59542 24-10-25 13:22:00 00 0 0 847.9 UTC(NIST) *
```

## Как это работает

1. Клиент открывает TCP-соединение с сервером на порту 13
2. Сервер отправляет строку с текущей датой/временем и закрывает соединение
3. Клиент выводит полученные данные на экран

### Методы подключения

- **/dev/tcp** (встроенная возможность Bash) — основной метод
- **nc (netcat)** — резервный метод

## Тестирование

### 1. Подключение к публичному серверу

```bash
./daytime_client.sh
```

### 2. Проверка обработки ошибок

```bash
# Неверный адрес сервера
./daytime_client.sh -s 192.0.2.1

# Закрытый порт
./daytime_client.sh -s localhost -p 1

# Слишком маленький таймаут
./daytime_client.sh -t 1
```

### 3. Локальный сервер (опционально)

```bash
# Установка Daytime сервера через xinetd
sudo apt update && sudo apt install xinetd -y
sudo bash -c 'cat > /etc/xinetd.d/daytime << EOF
service daytime
{
    disable         = no
    type            = INTERNAL
    id              = daytime-stream
    socket_type     = stream
    protocol        = tcp
    user            = root
    wait            = no
}
EOF'
sudo systemctl restart xinetd

# Проверка
./daytime_client.sh -s localhost
```

## Отладка

```bash
# Проверка сетевой доступности
ping -c 1 time.nist.gov

# Проверка порта через nc
echo "" | nc -w 5 time.nist.gov 13

# Запуск с отладкой
bash -x daytime_client.sh
```

## Структура кода

```
daytime_client.sh
├── Парсинг аргументов (-s, -p, -t)
├── Функция get_daytime_devtcp() - метод /dev/tcp
├── Функция get_daytime_nc() - метод netcat
├── Функция get_daytime() - общая логика с fallback
└── Обработка ошибок и подсказки
```
