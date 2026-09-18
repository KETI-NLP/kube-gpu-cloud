"""Inference plans require current submit authority and make no durable execution changes."""

import hashlib

from gpu_platform.domain.serving import plan


class ServingPlans:
    def __init__(self, uow):
        self.uow = uow

    def validate(self, credential, project, seconds):
        with self.uow() as u:
            actor = u.identity.authenticate(hashlib.sha256(credential.encode()).hexdigest())
            u.identity.authorize(actor, project, "submit")
            return plan(project, seconds)
