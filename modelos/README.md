# Modelos LDA congelados

`modelo_lda_participante1.json` y `modelo_lda_participante2.json` son los modelos actuales. `historial/modelo_lda_participante2_v1.json` se congeló antes de recibir la sesión del participante 2 de las 22:11 y se usa solo para esa validación externa.

Cada JSON contiene rasgos, normalización, clases, pesos, sesgos y archivos de entrenamiento. El ejemplo de inferencia sin scikit-learn está en el [README raíz](../README.md#-modelo). El pipeline que reproduce estos modelos está en [`../src/entrenar_modelo.py`](../src/entrenar_modelo.py).

Los modelos son específicos de participantes y permanecen en el repo local solicitado por el usuario. No publicar hasta documentar consentimiento y permiso de redistribución de datos derivados.
