"""Tests du générateur SSE de suivi des jobs."""

import asyncio

from gopay.jobs import Job
from gopay.routers.predictions import flux_job


def test_r21_flux_job_deja_termine() -> None:
    job = Job("job-1", "ibrahima", 10, statut="done", traitees=10, resultat="ligne,score,decision\n")
    messages = asyncio.run(collecter(flux_job(job)))
    assert len(messages) == 1
    assert "event: fin" in messages[0]


async def collecter(flux):
    return [message async for message in flux]

