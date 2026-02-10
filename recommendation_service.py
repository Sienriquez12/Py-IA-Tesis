"""
RECOMMENDATION SERVICE: Algoritmo de Inteligencia Artificial
Responsabilidad: Implementar clustering, matriz de afinidad y algoritmo genético
Basado en tesis.py pero con datos reales de PostgreSQL
"""

import numpy as np
import random
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.preprocessing import MultiLabelBinarizer
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from typing import List, Dict, Tuple
from recommendation_repository import RecommendationRepository
import time

class RecommendationService:
    """Servicio de recomendación de clubes usando IA"""
    
    @staticmethod
    def generar_recomendaciones(student_id: int) -> Dict:
        """
        Método principal: Genera recomendaciones para un estudiante
        Sigue el flujo de tesis.py:
        1. Obtención de datos
        2. Clustering (opcional, para contexto)
        3. Matriz de afinidad
        4. Optimización (selección de mejores matches)
        """
        tiempo_inicio = time.time()
        
        print(f"\n{'='*60}")
        print(f"🤖 INICIANDO RECOMENDACIÓN PARA ESTUDIANTE ID: {student_id}")
        print(f"{'='*60}\n")
        
        # ========================================
        # FASE 1: OBTENCIÓN DE DATOS
        # ========================================
        print("📊 FASE 1: Obteniendo datos desde PostgreSQL...")
        
        estudiante = RecommendationRepository.obtener_estudiante_completo(student_id)
        if not estudiante:
            return {
                'error': True,
                'mensaje': f'Estudiante con ID {student_id} no encontrado'
            }
        
        clubes = RecommendationRepository.obtener_clubes_activos()
        if not clubes:
            return {
                'error': True,
                'mensaje': 'No hay clubes disponibles para recomendar'
            }
        
        print(f"✓ Estudiante: {estudiante['nombre_completo']}")
        print(f"✓ Carrera: {estudiante['career_name']}")
        print(f"✓ Intereses: {len(estudiante['intereses'])} registrados")
        print(f"✓ Soft Skills: {len(estudiante['soft_skills'])} registradas")
        print(f"✓ Clubes disponibles: {len(clubes)}")
        
        # Validación: estudiante debe tener intereses
        if not estudiante['intereses']:
            return {
                'error': True,
                'mensaje': 'El estudiante no tiene intereses registrados'
            }

        output_dir = os.getenv('RECOMMENDATION_PLOTS_DIR', 'outputs')
        
        # ========================================
        # FASE 2: CLUSTERING (Contexto de población)
        # ========================================
        print(f"\n{'='*60}")
        print("🔍 FASE 2: Análisis de contexto (Clustering)")
        print(f"{'='*60}")
        
        grupo_cluster = RecommendationService._realizar_clustering(estudiante, student_id)
        print(f"✓ Estudiante asignado al grupo: {grupo_cluster}")

        clustering_plots = RecommendationService.generar_graficos_clustering(
            student_id=student_id,
            output_dir=output_dir
        )
        
        # ========================================
        # FASE 3: MATRIZ DE AFINIDAD
        # ========================================
        print(f"\n{'='*60}")
        print("🧮 FASE 3: Calculando Matriz de Afinidad")
        print(f"{'='*60}")
        
        matriz_afinidad = RecommendationService._calcular_matriz_afinidad(
            estudiante, clubes
        )
        
        print(f"✓ Matriz calculada: {len(clubes)} clubes evaluados")
        print(f"✓ Scores: min={np.min(matriz_afinidad):.2f}, max={np.max(matriz_afinidad):.2f}")
        
        # ========================================
        # FASE 4: SELECCIÓN Y RANKING
        # ========================================
        print(f"\n{'='*60}")
        print("🏆 FASE 4: Generando Ranking de Recomendaciones")
        print(f"{'='*60}")
        
        recomendaciones = RecommendationService._generar_ranking(
            estudiante, clubes, matriz_afinidad
        )

        # ========================================
        # MÉTRICAS DE EVALUACIÓN
        # ========================================
        print(f"\n{'='*60}")
        print("📏 MÉTRICAS: Exactitud, F1-Score y Hit@K")
        print(f"{'='*60}")

        clubes_reales = RecommendationRepository.obtener_clubes_reales_estudiante(student_id)
        top_k = int(os.getenv('RECOMMENDATION_HIT_K', '5'))
        metricas = RecommendationService._calcular_metricas_recomendacion(
            recomendaciones=recomendaciones,
            clubes_reales=clubes_reales,
            total_clubes=len(clubes),
            k=top_k
        )
        metricas['k'] = top_k

        metricas_path = os.path.join(
            output_dir,
            f"metricas_student_{student_id}.png"
        )
        metricas_plot = RecommendationService.generar_grafico_metricas(
            metricas=metricas,
            output_path=metricas_path
        )

        print(
            f"✓ Métricas: accuracy={metricas['accuracy']:.3f}, "
            f"f1={metricas['f1_score']:.3f}, hit@{top_k}={metricas['hit_at_k']:.3f}"
        )
        
        # ========================================
        # FASE 5: CONVERGENCIA (Asignación)
        # ========================================
        print(f"\n{'='*60}")
        print("📈 FASE 5: Generando gráfico de convergencia")
        print(f"{'='*60}")

        output_path = os.path.join(
            output_dir,
            f"convergencia_asignacion_student_{student_id}.png"
        )

        convergencia = RecommendationService.generar_grafico_convergencia_asignacion(
            matriz_afinidad=matriz_afinidad.reshape(1, -1),
            clubes=clubes,
            output_path=output_path
        )

        if convergencia.get('output_path'):
            print(f"✓ Gráfico guardado en: {convergencia['output_path']}")
        else:
            print("⚠️  No se generó el gráfico de convergencia")

        # ========================================
        # FASE 6: COMPARATIVA MANUAL VS AUTOMÁTICA
        # ========================================
        print(f"\n{'='*60}")
        print("📊 FASE 6: Comparativa Manual vs Automática")
        print(f"{'='*60}")

        comp_path = os.path.join(
            output_dir,
            f"comparativa_manual_vs_automatica_student_{student_id}.png"
        )

        comparativa = RecommendationService.generar_comparativa_manual_vs_automatica(
            matriz_afinidad=matriz_afinidad.reshape(1, -1),
            clubes=clubes,
            mejor_individuo_automatico=convergencia.get('mejor_individuo'),
            output_path=comp_path
        )

        if comparativa.get('output_path'):
            print(f"✓ Comparativa guardada en: {comparativa['output_path']}")
        else:
            print("⚠️  No se generó la comparativa")

        # ========================================
        # RESULTADOS
        # ========================================
        tiempo_total = time.time() - tiempo_inicio
        
        print(f"\n{'='*60}")
        print("✅ RECOMENDACIÓN COMPLETADA")
        print(f"{'='*60}")
        print(f"⏱️  Tiempo total: {tiempo_total:.2f} segundos")
        print(f"📋 Top {min(5, len(recomendaciones))} recomendaciones generadas\n")
        
        # Guardar en BD
        RecommendationRepository.guardar_recomendaciones(student_id, recomendaciones[:10])
        
        return {
            'error': False,
            'estudiante': {
                'id': estudiante['id'],
                'nombre': estudiante['nombre_completo'],
                'carrera': estudiante['career_name'],
                'semestre': estudiante['semester_number'],
                'intereses': [i['name'] for i in estudiante['intereses']],
                'grupo_cluster': grupo_cluster
            },
            'recomendaciones': recomendaciones,
            'metadata': {
                'total_clubes_evaluados': len(clubes),
                'tiempo_procesamiento_segundos': round(tiempo_total, 2),
                'algoritmo': 'Matriz de Afinidad + Filtros Inteligentes',
                'convergencia': {
                    'mejor_fitness': convergencia.get('mejor_fitness'),
                    'output_path': convergencia.get('output_path')
                },
                'comparativa': {
                    'fitness_manual': comparativa.get('fitness_manual'),
                    'fitness_automatico': comparativa.get('fitness_automatico'),
                    'output_path': comparativa.get('output_path')
                },
                'metricas': {
                    'accuracy': metricas['accuracy'],
                    'precision': metricas['precision'],
                    'recall': metricas['recall'],
                    'f1_score': metricas['f1_score'],
                    'hit_at_k': metricas['hit_at_k'],
                    'k': top_k,
                    'clubes_reales': clubes_reales,
                    'output_path': metricas_plot.get('output_path')
                },
                'clustering': {
                    'cluster_scatter': clustering_plots.get('cluster_scatter'),
                    'cluster_counts': clustering_plots.get('cluster_counts')
                }
            }
        }
    
    @staticmethod
    def _realizar_clustering(estudiante: Dict, student_id: int) -> int:
        """
        FASE 2A: Clustering para entender el contexto poblacional
        Similar a tesis.py líneas 71-99
        """
        try:
            # Obtener otros estudiantes para clustering
            estudiantes = RecommendationRepository.obtener_estudiantes_para_clustering(50)
            
            if len(estudiantes) < 4:
                return 0  # No hay suficientes datos para clustering
            
            # Asegurar que el estudiante objetivo esté en la lista
            if not any(e['id'] == student_id for e in estudiantes):
                estudiantes.append(estudiante)
            
            # Convertir intereses a matriz binaria
            mlb = MultiLabelBinarizer()
            intereses_nombres = [[i['name'] for i in e['intereses']] for e in estudiantes]
            matriz_intereses = mlb.fit_transform(intereses_nombres)
            
            # Aplicar K-Means
            n_clusters = min(4, len(estudiantes))
            kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
            grupos = kmeans.fit_predict(matriz_intereses)
            
            # Encontrar el grupo del estudiante objetivo
            idx_estudiante = next(i for i, e in enumerate(estudiantes) if e['id'] == student_id)
            return int(grupos[idx_estudiante])
            
        except Exception as e:
            print(f"⚠️  Clustering falló: {str(e)}")
            return 0
    
    @staticmethod
    def _calcular_matriz_afinidad(estudiante: Dict, clubes: List[Dict]) -> np.ndarray:
        """
        FASE 2B: Cálculo de afinidad estudiante-club
        Similar a tesis.py líneas 101-140
        """
        # Calculamos scores "crudos" por club
        matriz = np.zeros(len(clubes))

        for j, club in enumerate(clubes):
            score = RecommendationService._calcular_afinidad_individual(estudiante, club)
            matriz[j] = score

        # Normalizar la matriz al rango 0.0 - 1.0 para que el mayor score valga 1.0 (100%)
        max_val = float(np.max(matriz)) if matriz.size > 0 else 0.0
        if max_val > 0:
            matriz = matriz / max_val

        return matriz
    
    @staticmethod
    def _calcular_afinidad_individual(estudiante: Dict, club: Dict) -> float:
        """
        Calcula el score de afinidad entre un estudiante y un club
        Basado en múltiples factores ponderados
        """
        score = 0.0
        
        # FACTOR 1: Coincidencia de Intereses (40%)
        intereses_estudiante = set(i['name'] for i in estudiante['intereses'])
        intereses_club = set(i['name'] for i in club['intereses'])
        
        if intereses_club:
            coincidencias_intereses = len(intereses_estudiante.intersection(intereses_club))
            score += (coincidencias_intereses / max(len(intereses_club), 1)) * 0.40
        
        # FACTOR 2: Coincidencia de Soft Skills (25%)
        skills_estudiante = set(s['name'] for s in estudiante['soft_skills'])
        skills_club = set(s['name'] for s in club['soft_skills'])
        
        if skills_club:
            coincidencias_skills = len(skills_estudiante.intersection(skills_club))
            score += (coincidencias_skills / max(len(skills_club), 1)) * 0.25
        
        # FACTOR 3: Compatibilidad de Carrera (15%)
        if estudiante['career_name'] in club['target_careers']:
            score += 0.15
        
        # FACTOR 4: Razones/Motivaciones (10%)
        reasons_estudiante = set(r['name'] for r in estudiante['preferred_reasons'])
        reasons_club = set(r['name'] for r in club['reasons'])
        
        if reasons_club and reasons_estudiante:
            coincidencias_reasons = len(reasons_estudiante.intersection(reasons_club))
            score += (coincidencias_reasons / max(len(reasons_club), 1)) * 0.10
        
        # FACTOR 5: Semestre compatible (5%)
        if club['min_semester'] <= estudiante['semester_number'] <= club['max_semester']:
            score += 0.05
        
        # FACTOR 6: Disponibilidad horaria (5%)
        if estudiante['weekly_availability_hours'] >= club['weekly_hours']:
            score += 0.05
        
        # PENALIZACIÓN: Club lleno
        if club['miembros_actuales'] >= club['capacity']:
            score *= 0.5  # Reducir score a la mitad si está lleno
        
        return min(score, 1.0)  # Normalizar a máximo 1.0
    
    @staticmethod
    def _generar_ranking(estudiante: Dict, clubes: List[Dict], matriz: np.ndarray) -> List[Dict]:
        """
        FASE 4: Genera ranking final de recomendaciones
        Ordena clubes por afinidad y aplica filtros
        """
        recomendaciones = []
        
        for i, club in enumerate(clubes):
            afinidad = matriz[i]
            
            # Sin filtro mínimo de afinidad (mostrar todos los clubes)
            # Filtro de capacidad (permitir hasta 110% de capacidad)
            if club['miembros_actuales'] >= club['capacity'] * 1.1:
                continue
            
            recomendaciones.append({
                'club_id': club['id'],
                'club_name': club['name'],
                'club_type': club['club_type'],
                'afinidad': round(float(afinidad), 3),
                'afinidad_porcentaje': round(float(afinidad) * 100, 1),
                'capacidad_disponible': club['capacity'] - club['miembros_actuales'],
                'horas_semanales': club['weekly_hours'],
                'descripcion': club['description'],
                'razones_match': RecommendationService._generar_explicacion(estudiante, club, afinidad)
            })
        
        # Ordenar por afinidad descendente
        recomendaciones.sort(key=lambda x: x['afinidad'], reverse=True)
        
        # Retornar todas las recomendaciones encontradas
        return recomendaciones
    
    @staticmethod
    def _generar_explicacion(estudiante: Dict, club: Dict, afinidad: float) -> List[str]:
        """Genera explicación de por qué se recomienda este club"""
        razones = []
        
        # Intereses compartidos
        intereses_comunes = set(i['name'] for i in estudiante['intereses']).intersection(
            set(i['name'] for i in club['intereses'])
        )
        if intereses_comunes:
            razones.append(f"Comparten intereses: {', '.join(list(intereses_comunes)[:3])}")
        
        # Skills compartidas
        skills_comunes = set(s['name'] for s in estudiante['soft_skills']).intersection(
            set(s['name'] for s in club['soft_skills'])
        )
        if skills_comunes:
            razones.append(f"Desarrollarás: {', '.join(list(skills_comunes)[:2])}")
        
        # Carrera compatible
        if estudiante['career_name'] in club['target_careers']:
            razones.append(f"Orientado a tu carrera: {estudiante['career_name']}")
        
        # Alta afinidad
        if afinidad >= 0.7:
            razones.append("¡Match perfecto! (70%+ compatibilidad)")
        elif afinidad >= 0.5:
            razones.append("Buena compatibilidad (50%+)")
        
        return razones[:4]  # Máximo 4 razones

    @staticmethod
    def generar_grafico_convergencia_asignacion(
        matriz_afinidad: np.ndarray,
        clubes: List[Dict],
        generaciones: int = 80,
        poblacion_size: int = 50,
        elitismo: int = 10,
        prob_mutacion: float = 0.1,
        output_path: str | None = None
    ) -> Dict:
        """
        Genera un gráfico de convergencia del algoritmo genético para asignación.
        Muestra cómo mejora el fitness a través de las generaciones.
        """
        if matriz_afinidad.size == 0:
            return {
                'historial_fitness': [],
                'mejor_fitness': 0.0,
                'output_path': None
            }

        if matriz_afinidad.ndim == 1:
            matriz_afinidad = matriz_afinidad.reshape(1, -1)

        n_estudiantes, n_clubes = matriz_afinidad.shape
        if n_clubes == 0 or n_estudiantes == 0:
            return {
                'historial_fitness': [],
                'mejor_fitness': 0.0,
                'output_path': None
            }

        capacidades = [c['capacity'] for c in clubes]

        def fitness(ind: List[int]) -> float:
            score = 0.0
            cnt = [0] * n_clubes

            for id_est, id_club in enumerate(ind):
                if id_club != -1:
                    score += matriz_afinidad[id_est, id_club]
                    cnt[id_club] += 1

            penalizacion = sum(
                (c - cap) * 10 for c, cap in zip(cnt, capacidades) if c > cap
            )
            return score - penalizacion

        poblacion = [
            [random.randint(-1, n_clubes - 1) for _ in range(n_estudiantes)]
            for _ in range(poblacion_size)
        ]

        historial = []

        for _ in range(generaciones):
            poblacion.sort(key=fitness, reverse=True)
            mejor_fitness = fitness(poblacion[0])
            historial.append(float(mejor_fitness))

            nueva_pob = poblacion[:max(1, elitismo)]
            while len(nueva_pob) < poblacion_size:
                p1, p2 = random.sample(poblacion[:max(2, elitismo)], 2)
                cut = random.randint(1, n_estudiantes - 1) if n_estudiantes > 1 else 1
                hijo = p1[:cut] + p2[cut:]
                if random.random() < prob_mutacion:
                    idx = random.randint(0, n_estudiantes - 1)
                    hijo[idx] = random.randint(-1, n_clubes - 1)
                nueva_pob.append(hijo)
            poblacion = nueva_pob

        if output_path:
            dir_name = os.path.dirname(output_path)
            if dir_name:
                os.makedirs(dir_name, exist_ok=True)
            plt.style.use('ggplot')
            plt.figure(figsize=(9, 5))
            plt.plot(range(1, generaciones + 1), historial, marker='o', linewidth=1.5)
            plt.title('Convergencia del Fitness (Asignación)')
            plt.xlabel('Generación')
            plt.ylabel('Fitness')
            plt.tight_layout()
            plt.savefig(output_path, dpi=150)
            plt.close()

        return {
            'historial_fitness': historial,
            'mejor_fitness': float(historial[-1]) if historial else 0.0,
            'mejor_individuo': poblacion[0] if poblacion else None,
            'output_path': output_path
        }

    @staticmethod
    def generar_comparativa_manual_vs_automatica(
        matriz_afinidad: np.ndarray,
        clubes: List[Dict],
        mejor_individuo_automatico: List[int] | None,
        output_path: str | None = None
    ) -> Dict:
        """
        Genera una comparativa entre asignación manual (greedy) y automática (GA).
        """
        if matriz_afinidad.size == 0:
            return {
                'fitness_manual': 0.0,
                'fitness_automatico': 0.0,
                'output_path': None
            }

        if matriz_afinidad.ndim == 1:
            matriz_afinidad = matriz_afinidad.reshape(1, -1)

        n_estudiantes, n_clubes = matriz_afinidad.shape
        if n_clubes == 0 or n_estudiantes == 0:
            return {
                'fitness_manual': 0.0,
                'fitness_automatico': 0.0,
                'output_path': None
            }

        capacidades = [c['capacity'] for c in clubes]

        def fitness(ind: List[int]) -> float:
            score = 0.0
            cnt = [0] * n_clubes
            for id_est, id_club in enumerate(ind):
                if id_club != -1:
                    score += matriz_afinidad[id_est, id_club]
                    cnt[id_club] += 1
            penalizacion = sum(
                (c - cap) * 10 for c, cap in zip(cnt, capacidades) if c > cap
            )
            return score - penalizacion

        # Manual (greedy por estudiante, respetando capacidad)
        asignacion_manual = [-1] * n_estudiantes
        cupos = capacidades[:]
        for i in range(n_estudiantes):
            orden = np.argsort(matriz_afinidad[i])[::-1]
            elegido = -1
            for club_idx in orden:
                if cupos[club_idx] > 0:
                    elegido = int(club_idx)
                    cupos[club_idx] -= 1
                    break
            asignacion_manual[i] = elegido

        fitness_manual = float(fitness(asignacion_manual))

        # Automática (mejor individuo del GA)
        if mejor_individuo_automatico is None:
            fitness_automatico = 0.0
        else:
            fitness_automatico = float(fitness(mejor_individuo_automatico))

        if output_path:
            dir_name = os.path.dirname(output_path)
            if dir_name:
                os.makedirs(dir_name, exist_ok=True)
            plt.style.use('ggplot')
            plt.figure(figsize=(6, 4))
            labels = ['Manual (Greedy)', 'Automático (GA)']
            values = [fitness_manual, fitness_automatico]
            plt.bar(labels, values, color=['#60a5fa', '#22c55e'])
            plt.title('Comparativa Manual vs Automática')
            plt.ylabel('Fitness')
            plt.tight_layout()
            plt.savefig(output_path, dpi=150)
            plt.close()

        return {
            'fitness_manual': fitness_manual,
            'fitness_automatico': fitness_automatico,
            'output_path': output_path
        }

    @staticmethod
    def generar_graficos_clustering(student_id: int, output_dir: str) -> Dict:
        """
        Genera gráficos de clustering (K-Means) para visualización y contexto.
        """
        try:
            estudiantes = RecommendationRepository.obtener_estudiantes_para_clustering(200)
            if not any(e['id'] == student_id for e in estudiantes):
                estudiante_obj = RecommendationRepository.obtener_estudiante_completo(student_id)
                if estudiante_obj and estudiante_obj.get('intereses'):
                    estudiantes.append(estudiante_obj)

            if len(estudiantes) == 0:
                return {'cluster_scatter': None, 'cluster_counts': None}

            mlb = MultiLabelBinarizer()
            intereses_nombres = [[i['name'] for i in e['intereses']] for e in estudiantes]
            matriz_intereses = mlb.fit_transform(intereses_nombres)

            if matriz_intereses.size == 0:
                matriz_intereses = np.zeros((len(estudiantes), 1))

            n_clusters = min(4, len(estudiantes))
            if n_clusters < 1:
                n_clusters = 1

            if len(estudiantes) == 1:
                grupos = np.zeros(1, dtype=int)
            else:
                kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
                grupos = kmeans.fit_predict(matriz_intereses)

            # PCA 2D para scatter (fallback si hay pocas muestras)
            if matriz_intereses.shape[0] < 2 or matriz_intereses.shape[1] < 2:
                coords = np.zeros((matriz_intereses.shape[0], 2))
            else:
                pca = PCA(n_components=2, random_state=42)
                coords = pca.fit_transform(matriz_intereses)

            # Marcar estudiante objetivo si está presente
            idx_estudiante = next((i for i, e in enumerate(estudiantes) if e['id'] == student_id), None)

            os.makedirs(output_dir, exist_ok=True)
            scatter_path = os.path.join(output_dir, f"kmeans_scatter_student_{student_id}.png")
            counts_path = os.path.join(output_dir, f"kmeans_counts_student_{student_id}.png")

            plt.style.use('ggplot')
            plt.figure(figsize=(7, 5))
            for g in range(n_clusters):
                mask = grupos == g
                plt.scatter(coords[mask, 0], coords[mask, 1], s=40, label=f"Cluster {g}")
            if idx_estudiante is not None:
                plt.scatter(coords[idx_estudiante, 0], coords[idx_estudiante, 1],
                            s=120, c='black', marker='*', label='Estudiante')
            plt.title('K-Means: Estudiantes por intereses (PCA 2D)')
            plt.xlabel('Componente 1')
            plt.ylabel('Componente 2')
            plt.legend(loc='best', fontsize=8)
            plt.tight_layout()
            plt.savefig(scatter_path, dpi=150)
            plt.close()

            # Distribución por cluster
            plt.figure(figsize=(6, 4))
            values = [int(np.sum(grupos == g)) for g in range(n_clusters)]
            plt.bar([f"C{g}" for g in range(n_clusters)], values, color='#60a5fa')
            plt.title('Distribución de estudiantes por cluster')
            plt.xlabel('Cluster')
            plt.ylabel('Cantidad')
            plt.tight_layout()
            plt.savefig(counts_path, dpi=150)
            plt.close()

            print(f"✓ K-Means scatter guardado en: {scatter_path}")
            print(f"✓ K-Means counts guardado en: {counts_path}")

            return {
                'cluster_scatter': scatter_path,
                'cluster_counts': counts_path
            }
        except Exception as e:
            print(f"⚠️  Error generando gráficos de clustering: {str(e)}")
            return {'cluster_scatter': None, 'cluster_counts': None}

    @staticmethod
    def _calcular_metricas_recomendacion(
        recomendaciones: List[Dict],
        clubes_reales: List[int],
        total_clubes: int,
        k: int = 5
    ) -> Dict:
        """
        Calcula métricas: Exactitud (Accuracy), Precision, Recall, F1-Score y Hit@K.
        Usa como ground truth los clubes reales del estudiante (club_member).
        """
        if total_clubes <= 0:
            return {
                'accuracy': 0.0,
                'precision': 0.0,
                'recall': 0.0,
                'f1_score': 0.0,
                'hit_at_k': 0.0
            }

        relevantes = set(clubes_reales or [])
        top_k_recs = [r['club_id'] for r in recomendaciones[:max(1, k)]]
        pred = set(top_k_recs)

        tp = len(pred.intersection(relevantes))
        fp = len(pred) - tp
        fn = len(relevantes) - tp
        tn = total_clubes - (tp + fp + fn)
        tn = max(tn, 0)

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
        accuracy = (tp + tn) / total_clubes if total_clubes > 0 else 0.0
        hit_at_k = 1.0 if tp > 0 else 0.0

        return {
            'accuracy': float(accuracy),
            'precision': float(precision),
            'recall': float(recall),
            'f1_score': float(f1),
            'hit_at_k': float(hit_at_k)
        }

    @staticmethod
    def generar_grafico_metricas(metricas: Dict, output_path: str | None = None) -> Dict:
        """
        Genera un gráfico de barras para las métricas de evaluación.
        """
        if not metricas:
            return {'output_path': None}

        if output_path:
            dir_name = os.path.dirname(output_path)
            if dir_name:
                os.makedirs(dir_name, exist_ok=True)

            labels = ['Accuracy', 'Precision', 'Recall', 'F1-Score', f"Hit@{metricas.get('k', 'K')}"]
            values = [
                metricas.get('accuracy', 0),
                metricas.get('precision', 0),
                metricas.get('recall', 0),
                metricas.get('f1_score', 0),
                metricas.get('hit_at_k', 0)
            ]

            plt.style.use('ggplot')
            plt.figure(figsize=(7, 4))
            plt.bar(labels, values, color=['#60a5fa', '#f59e0b', '#10b981', '#a78bfa', '#ef4444'])
            plt.ylim(0, 1.0)
            plt.title('Métricas de Evaluación')
            plt.ylabel('Valor')
            plt.tight_layout()
            plt.savefig(output_path, dpi=150)
            plt.close()

        return {'output_path': output_path}

