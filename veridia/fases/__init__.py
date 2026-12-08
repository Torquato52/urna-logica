"""As cinco fases do jogo."""

from veridia.fases.fase1_arquivo import FaseArquivo
from veridia.fases.fase2_triagem import FaseTriagem
from veridia.fases.fase3_mapa import FaseMapa
from veridia.fases.fase4_cofre import FaseCofre
from veridia.fases.fase5_auditoria import FaseAuditoria

FASES = [FaseArquivo, FaseTriagem, FaseMapa, FaseCofre, FaseAuditoria]

__all__ = ["FASES", "FaseArquivo", "FaseTriagem", "FaseMapa", "FaseCofre", "FaseAuditoria"]
