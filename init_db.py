import os

import mysql.connector

ROOT_PASSWORD = os.getenv("MYSQL_ROOT_PASSWORD", "")

DB_NAME = "factory_it_db"



def init_database():
    conn = mysql.connector.connect(
        host="localhost",
        port=3306,
        user="root",
        password=ROOT_PASSWORD
    )
    cursor = conn.cursor()

    print("1. Создаю базу данных...")
    cursor.execute(f"DROP DATABASE IF EXISTS {DB_NAME}")
    cursor.execute(
        f"CREATE DATABASE {DB_NAME} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
    )
    cursor.execute(f"USE {DB_NAME}")

    print("2. Создаю таблицы...")
    # Цеха и отделы завода
    cursor.execute("""
        CREATE TABLE departments (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            building VARCHAR(50) NOT NULL,
            room VARCHAR(30) NOT NULL
        ) ENGINE=InnoDB
    """)

    # Сотрудники завода
    cursor.execute("""
        CREATE TABLE employees (
            id INT AUTO_INCREMENT PRIMARY KEY,
            full_name VARCHAR(120) NOT NULL,
            position VARCHAR(100) NOT NULL,
            department_id INT NOT NULL,
            phone VARCHAR(30),
            FOREIGN KEY (department_id) REFERENCES departments(id)
                ON DELETE RESTRICT ON UPDATE CASCADE
        ) ENGINE=InnoDB
    """)

    # ИТ-оборудование
    cursor.execute("""
        CREATE TABLE equipment (
            id INT AUTO_INCREMENT PRIMARY KEY,
            inv_number VARCHAR(30) NOT NULL UNIQUE,
            name VARCHAR(120) NOT NULL,
            category ENUM('ПК', 'Сервер', 'Принтер', 'Сетевое оборудование', 'Монитор', 'ИБП') NOT NULL,
            serial_number VARCHAR(60) NOT NULL,
            status ENUM('В работе', 'В ремонте', 'На складе', 'Списано') NOT NULL DEFAULT 'В работе',
            department_id INT NOT NULL,
            responsible_id INT,
            purchase_date DATE NOT NULL,
            FOREIGN KEY (department_id) REFERENCES departments(id)
                ON DELETE RESTRICT ON UPDATE CASCADE,
            FOREIGN KEY (responsible_id) REFERENCES employees(id)
                ON DELETE SET NULL ON UPDATE CASCADE
        ) ENGINE=InnoDB
    """)

    # Заявки на обслуживание
    cursor.execute("""
        CREATE TABLE tickets (
            id INT AUTO_INCREMENT PRIMARY KEY,
            equipment_id INT NOT NULL,
            requester_id INT NOT NULL,
            technician_name VARCHAR(120) DEFAULT 'Не назначен',
            issue_description TEXT NOT NULL,
            priority ENUM('Низкий', 'Средний', 'Высокий', 'Критический') NOT NULL DEFAULT 'Средний',
            status ENUM('Открыта', 'В работе', 'Закрыта') NOT NULL DEFAULT 'Открыта',
            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            closed_at DATETIME NULL,
            resolution TEXT NULL,
            FOREIGN KEY (equipment_id) REFERENCES equipment(id)
                ON DELETE CASCADE ON UPDATE CASCADE,
            FOREIGN KEY (requester_id) REFERENCES employees(id)
                ON DELETE RESTRICT ON UPDATE CASCADE
        ) ENGINE=InnoDB
    """)

    # Журнал аудита действий в БД
    cursor.execute("""
        CREATE TABLE audit_log (
            id INT AUTO_INCREMENT PRIMARY KEY,
            event_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            db_user VARCHAR(100) NOT NULL,
            table_name VARCHAR(50) NOT NULL,
            action_type VARCHAR(20) NOT NULL,
            record_id INT NOT NULL,
            details VARCHAR(255) NOT NULL
        ) ENGINE=InnoDB
    """)

    print("3. Создаю индексы и представление (VIEW)...")
    cursor.execute("CREATE INDEX idx_equipment_status ON equipment(status)")
    cursor.execute("CREATE INDEX idx_equipment_dept ON equipment(department_id)")
    cursor.execute("CREATE INDEX idx_tickets_status_date ON tickets(status, created_at)")

    cursor.execute("""
        CREATE VIEW v_tickets_detailed AS
        SELECT
            t.id AS ticket_id,
            e.inv_number,
            e.name AS equipment_name,
            d.name AS department_name,
            emp.full_name AS requester_name,
            t.technician_name,
            t.priority,
            t.status,
            t.issue_description,
            t.created_at,
            t.closed_at,
            t.resolution
        FROM tickets t
        JOIN equipment e ON t.equipment_id = e.id
        JOIN departments d ON e.department_id = d.id
        JOIN employees emp ON t.requester_id = emp.id
    """)

    print("4. Создаю триггеры (автостатус техники + аудит)...")
    # Триггер 1: при создании заявки переводит технику в статус 'В ремонте' и пишет в аудит
    cursor.execute("""
        CREATE TRIGGER trg_ticket_after_insert
        AFTER INSERT ON tickets
        FOR EACH ROW
        BEGIN
            UPDATE equipment
            SET status = 'В ремонте'
            WHERE id = NEW.equipment_id;

            INSERT INTO audit_log (db_user, table_name, action_type, record_id, details)
            VALUES (
                USER(),
                'tickets',
                'INSERT',
                NEW.id,
                CONCAT('Создана заявка (приоритет: ', NEW.priority, ') для оборудования ID=', NEW.equipment_id)
            );
        END
    """)

    # Триггер 2: при закрытии заявки возвращает технику в статус 'В работе' и пишет в аудит
    cursor.execute("""
        CREATE TRIGGER trg_ticket_after_update
        AFTER UPDATE ON tickets
        FOR EACH ROW
        BEGIN
            IF NEW.status = 'Закрыта' AND OLD.status <> 'Закрыта' THEN
                UPDATE equipment
                SET status = 'В работе'
                WHERE id = NEW.equipment_id;
            END IF;

            INSERT INTO audit_log (db_user, table_name, action_type, record_id, details)
            VALUES (
                USER(),
                'tickets',
                'UPDATE',
                NEW.id,
                CONCAT('Статус заявки изменен: ', OLD.status, ' -> ', NEW.status)
            );
        END
    """)

    # Триггер 3: логирует удаление оборудования
    cursor.execute("""
        CREATE TRIGGER trg_equipment_after_delete
        AFTER DELETE ON equipment
        FOR EACH ROW
        BEGIN
            INSERT INTO audit_log (db_user, table_name, action_type, record_id, details)
            VALUES (
                USER(),
                'equipment',
                'DELETE',
                OLD.id,
                CONCAT('Удалено оборудование: ', OLD.inv_number, ' (', OLD.name, ')')
            );
        END
    """)

    print("5. Создаю хранимые процедуры...")
    cursor.execute("""
        CREATE PROCEDURE sp_create_ticket(
            IN p_equipment_id INT,
            IN p_requester_id INT,
            IN p_priority VARCHAR(20),
            IN p_description TEXT
        )
        BEGIN
            INSERT INTO tickets (equipment_id, requester_id, priority, issue_description)
            VALUES (p_equipment_id, p_requester_id, p_priority, p_description);
        END
    """)

    cursor.execute("""
        CREATE PROCEDURE sp_close_ticket(
            IN p_ticket_id INT,
            IN p_technician VARCHAR(120),
            IN p_resolution TEXT
        )
        BEGIN
            UPDATE tickets
            SET status = 'Закрыта',
                technician_name = p_technician,
                resolution = p_resolution,
                closed_at = NOW()
            WHERE id = p_ticket_id;
        END
    """)

    print("6. Заполняю тестовыми заводскими данными...")
    cursor.executemany(
        "INSERT INTO departments (name, building, room) VALUES (%s, %s, %s)",
        [
            ("Цех №1 (Механический)", "Корпус А", "101"),
            ("Цех №2 (Сборочный)", "Корпус Б", "204"),
            ("Отдел АСУ и ИТ", "Административный корпус", "305"),
            ("Бухгалтерия", "Административный корпус", "210"),
            ("Склад готовой продукции", "Складской терминал", "12"),
        ]
    )

    cursor.executemany(
        "INSERT INTO employees (full_name, position, department_id, phone) VALUES (%s, %s, %s, %s)",
        [
            ("Иванов Сергей Петрович", "Мастер смены", 1, "вн. 104"),
            ("Петрова Елена Викторовна", "Главный бухгалтер", 4, "вн. 215"),
            ("Соколов Дмитрий Андреевич", "Начальник цеха", 2, "вн. 188"),
            ("Козлов Алексей Игоревич", "Системный администратор", 3, "вн. 301"),
            ("Морозова Ольга Николаевна", "Кладовщик", 5, "вн. 412"),
        ]
    )

    cursor.executemany(
        """INSERT INTO equipment
           (inv_number, name, category, serial_number, status, department_id, responsible_id, purchase_date)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
        [
            ("INV-0001", "Сервер Dell PowerEdge R740", "Сервер", "SN-DL-88412", "В работе", 3, 4, "2023-05-14"),
            ("INV-0002", "ПК оператора цеха №1", "ПК", "SN-PC-10294", "В работе", 1, 1, "2024-02-10"),
            ("INV-0003", "МФУ Kyocera ECOSYS M2040dn", "Принтер", "SN-KY-55319", "В работе", 4, 2, "2023-11-20"),
            ("INV-0004", "Коммутатор Cisco Catalyst 2960", "Сетевое оборудование", "SN-CS-99102", "В работе", 3, 4, "2022-09-01"),
            ("INV-0005", "ПК учета отгрузок (Склад)", "ПК", "SN-PC-44821", "В работе", 5, 5, "2024-06-18"),
            ("INV-0006", "ИБП APC Smart-UPS 1500VA", "ИБП", "SN-AP-77210", "На складе", 3, 4, "2025-01-25"),
            ("INV-0007", "Принтер этикеток Zebra ZD421", "Принтер", "SN-ZB-31094", "В работе", 2, 3, "2024-08-05"),
        ]
    )

    # Создаем пару заявок через хранимую процедуру (заодно сработают триггеры!)
    cursor.callproc("sp_create_ticket", (2, 1, "Высокий", "Не загружается Windows после скачка напряжения"))
    cursor.callproc("sp_create_ticket", (7, 3, "Средний", "Замятие ленты этикеток, требуется чистка роликов"))

    print("7. Настраиваю роли и пользователей MySQL (политики безопасности)...")
    # Создаем роли
    cursor.execute("CREATE ROLE IF NOT EXISTS 'role_admin', 'role_tech', 'role_viewer'")

    # Назначаем права ролям
    cursor.execute(f"GRANT ALL PRIVILEGES ON {DB_NAME}.* TO 'role_admin'")

    cursor.execute(f"GRANT SELECT, INSERT, UPDATE ON {DB_NAME}.equipment TO 'role_tech'")
    cursor.execute(f"GRANT SELECT, INSERT, UPDATE ON {DB_NAME}.tickets TO 'role_tech'")
    cursor.execute(f"GRANT SELECT ON {DB_NAME}.departments TO 'role_tech'")
    cursor.execute(f"GRANT SELECT ON {DB_NAME}.employees TO 'role_tech'")
    cursor.execute(f"GRANT SELECT ON {DB_NAME}.v_tickets_detailed TO 'role_tech'")
    cursor.execute(f"GRANT SELECT ON {DB_NAME}.audit_log TO 'role_tech'")
    cursor.execute(f"GRANT EXECUTE ON {DB_NAME}.* TO 'role_tech'")

    cursor.execute(f"GRANT SELECT ON {DB_NAME}.* TO 'role_viewer'")

    # Создаем 3 учетки для входа из PyQt5
    users = [
        ("it_admin", "admin123", "role_admin"),
        ("it_tech", "tech123", "role_tech"),
        ("it_viewer", "viewer123", "role_viewer"),
    ]
    for username, pwd, role in users:
        cursor.execute(f"DROP USER IF EXISTS '{username}'@'localhost'")
        cursor.execute(f"CREATE USER '{username}'@'localhost' IDENTIFIED BY '{pwd}'")
        cursor.execute(f"GRANT '{role}' TO '{username}'@'localhost'")
        cursor.execute(f"SET DEFAULT ROLE '{role}' TO '{username}'@'localhost'")

    cursor.execute("FLUSH PRIVILEGES")
    conn.commit()
    cursor.close()
    conn.close()

    print("\nГОТОВО! База factory_it_db успешно развернута.")
    print("Учетные записи для входа в программу:")
    print("  - Администратор: it_admin  / admin123")
    print("  - Техник ИТ:     it_tech   / tech123")
    print("  - Наблюдатель:   it_viewer / viewer123")


if __name__ == "__main__":
    init_database()