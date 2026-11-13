SHELL := /bin/bash
COMPOSE := docker compose
# Git Bash en Windows convertiria /srv/scripts/... en una ruta de Windows
export MSYS_NO_PATHCONV := 1

.PHONY: demo up down reset seed migrar actas gps correo test capturas instructivo video paquete logs nginx-cert respaldo

## demo: todo desde cero (.env + certificado + build + up + migrar + seed + actas)
demo: nginx-cert
	@[ -f .env ] || (echo "== copiando .env desde .env.example =="; cp .env.example .env)
	$(COMPOSE) up -d --build
	$(MAKE) migrar
	$(MAKE) seed
	$(MAKE) gps
	$(MAKE) actas
	$(MAKE) respaldo
	@echo "== demo lista: https://localhost · https://localhost/api/v1/docs · http://localhost:5678 (n8n) =="

up:
	$(COMPOSE) up -d

down:
	$(COMPOSE) down

## reset: BORRA volumenes (pide confirmacion)
reset:
	@read -p "¿Borrar TODOS los volumenes (base de datos, n8n, Traccar)? [y/N] " r; \
	  if [ "$$r" = "y" ]; then $(COMPOSE) down -v; else echo "cancelado"; fi

nginx-cert:
	bash nginx/generar_certificado.sh

migrar:
	$(COMPOSE) exec -T api alembic upgrade head

seed:
	$(COMPOSE) exec -T api python /srv/scripts/seed.py

## respaldo: copia de la base y de los PDF ahora, sin esperar a las 23:30
respaldo:
	$(COMPOSE) exec -T respaldo python3 /srv/respaldo.py --ahora

## Objetivos de etapas siguientes: avisan y terminan bien mientras no exista su script
actas:
	@if [ -f scripts/generar_actas.py ]; then \
	  $(COMPOSE) exec -T api python /srv/scripts/generar_actas.py && \
	  $(COMPOSE) exec -T api python /srv/scripts/enviar_actas.py; \
	else echo "== actas: se agrega en la etapa de infracciones =="; fi

gps:
	$(COMPOSE) exec -T api python /srv/scripts/simular_gps.py

## correo: ultimos correos de la demo. Uso: make correo PARA=mkt@demo.local
correo:
	$(COMPOSE) exec -T api python /srv/scripts/ver_correo.py $(PARA)

## test: suite completa dentro de Docker (perfil test) contra Postgres efimero del servicio db
test:
	$(COMPOSE) --profile test run --rm test

capturas:
	$(COMPOSE) --profile capturas run --rm capturas

## instructivo: INSTRUCTIVO_DemoTrak.pdf (guia de evaluacion, guion y navegacion)
instructivo:
	$(COMPOSE) --profile instructivo run --rm instructivo

## video: graba el recorrido de la demo (opera sobre los datos; ver docs/guion_video.md)
video:
	$(COMPOSE) --profile video run --rm video

paquete:
	bash scripts/empaquetar.sh

logs:
	$(COMPOSE) logs -f --tail=100
