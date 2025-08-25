import sqlite3
import os

# Nombre del archivo de la base de datos
DB_FILENAME = 'quimo.db'

def agregar_columna_corte_semanal():
    """
    Añade la columna 'semana_cerrada' a la tabla 'produccion'.
    """
    db_path = os.path.abspath(DB_FILENAME)
    
    if not os.path.exists(db_path):
        print(f"Error: No se encontró el archivo de la base de datos en '{db_path}'")
        return

    connection = None
    try:
        # Conectar a la base de datos
        connection = sqlite3.connect(db_path)
        cursor = connection.cursor()

        print(f"Conectado a '{db_path}'. Intentando añadir la columna 'semana_cerrada'...")

        # El comando SQL para añadir la columna
        sql_command = "ALTER TABLE produccion ADD COLUMN semana_cerrada INTEGER DEFAULT 0;"
        
        # Ejecutar el comando
        cursor.execute(sql_command)
        
        # Guardar (confirmar) los cambios
        connection.commit()
        
        print("\n¡Éxito! La columna 'semana_cerrada' ha sido añadida a la tabla 'produccion'.")

    except sqlite3.Error as e:
        # Esto maneja el error si la columna ya existe, para que puedas ejecutar el script varias veces sin problemas
        if "duplicate column name" in str(e):
            print("\nInformación: La columna 'semana_cerrada' ya existe en la tabla. No se requiere ninguna acción.")
        else:
            print(f"\nOcurrió un error en la base de datos: {e}")
    
    finally:
        # Asegurarse de que la conexión siempre se cierre
        if connection:
            connection.close()
            print("Conexión a la base de datos cerrada.")

if __name__ == "__main__":
    # Esta línea asegura que la función se ejecute cuando corras el script
    agregar_columna_corte_semanal()