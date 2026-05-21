import unittest

from intent_router import RoteadorIntencao
from text_utils import limpar_para_tts, normalizar_comando


class InterpretacaoTest(unittest.TestCase):
    def test_normaliza_aliases(self):
        self.assertEqual(normalizar_comando("Jarvis, abrir zap"), "abrir whatsapp")

    def test_detecta_resumo_de_pesquisa(self):
        intent = RoteadorIntencao().classificar("pesquisa placas de vídeo e resume")
        self.assertEqual(intent.nome, "pesquisa_inteligente")
        self.assertEqual(intent.argumento, "placas de video")

    def test_detecta_parar_fala(self):
        intent = RoteadorIntencao().classificar("Jarvis, parar de falar")
        self.assertEqual(intent.nome, "parar_fala")

    def test_detecta_pesquisa_com_abertura(self):
        intent = RoteadorIntencao().classificar(
            "pesquisa melhores notebooks e abre primeiro resultado"
        )
        self.assertEqual(intent.nome, "pesquisa_abrir_primeiro")
        self.assertEqual(intent.argumento, "melhores notebooks")

    def test_limpa_markdown_para_tts(self):
        texto = limpar_para_tts("Veja **isso**: https://exemplo.com")
        self.assertNotIn("https://", texto)
        self.assertNotIn("*", texto)


if __name__ == "__main__":
    unittest.main()
