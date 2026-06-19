import pymysql

# Se connecter à MySQL sans spécifier de base de données
connection = pymysql.connect(
    host='localhost',
    user='root',
    password='345566Ee1705',
    charset='utf8mb4'
)

try:
    with connection.cursor() as cursor:
        # Créer la base si elle n'existe pas déjà
        cursor.execute("CREATE DATABASE IF NOT EXISTS uber_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        print("✅ Base de données 'uber_db' créée avec succès !")
except Exception as e:
    print(f"❌ Erreur : {e}")
finally:
    connection.close()