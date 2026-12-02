import sys
sys.path.insert(0, '.')
from scripts.etl_medico import run_etl_medico

resultado = run_etl_medico(max_por_query=5)
print('Artículos procesados:', resultado['resumen'].get('total_articulos', 0))
print('Ensayos clínicos:', resultado['resumen'].get('total_ensayos', 0))

# Versión en francés de los resúmenes (data/processed/traducciones_fr.json), con tope por corrida.
from scripts.traduccion_resumenes import completar_cache_etl
print('Resúmenes traducidos al francés en esta corrida:', completar_cache_etl(max_nuevas=40))
