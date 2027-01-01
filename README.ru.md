# Aurelius Agent Toolkit

Бесплатная локальная утилита для проверки и сопровождения навыков ИИ. Первая версия 0.1.0: проверка структуры SKILL.md, предупреждения об опасных текстовых шаблонах, хеширование версий, сравнение файлов и оценок на одинаковом наборе тестов. Не отправляет данные в сеть и не исполняет скрипты навыков.

Требуется Python 3.10+. Из папки проекта запустите:

```sh
python -m aurelius lint examples/skills/baseline/checklist
python -m examples.generate_demo
python -m aurelius compare examples/demo-output/suite.json examples/demo-output/baseline-scores.json examples/demo-output/candidate-scores.json
python -m unittest discover -s tests -v
```

Демонстрационные оценки вымышленные; они показывают механику сравнения, а не эффективность реального агента. Для реальной оценки предоставьте результаты одинаковых зафиксированных тестов для двух версий. Инструмент не является полноценным сканером безопасности и не гарантирует безопасность навыков. Подробный формат, команды и ограничения см. в [английском README](README.md).
