# Merge queues

Two branches can each be green alone and red together. A merge queue tests every change on top of the changes ahead of it, lands in order, and ejects only the change that breaks the combination. Fairness (FIFO), a hotfix lane (priority), and automatic ejection keep main green without a human traffic controller.
