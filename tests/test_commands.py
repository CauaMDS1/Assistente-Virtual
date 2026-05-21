import unittest

from commands import MotorComandos


class NavegadorFake:
    def pesquisar_google(self, query):
        return f"google:{query}"

    def pesquisar_youtube(self, query):
        return f"youtube:{query}"


class MotorComandosTest(unittest.TestCase):
    def setUp(self):
        self.motor = MotorComandos(lambda *args: None)
        self.motor.navegador = NavegadorFake()

    def test_remove_palavra_de_ativacao(self):
        self.assertEqual(
            self.motor._normalizar_texto("Jarvis, pesquisar python"),
            "pesquisar python",
        )

    def test_pesquisa_google_com_sinonimo(self):
        self.assertEqual(
            self.motor.executar("Jarvis, procure arquitetura limpa no Google"),
            "google:arquitetura limpa",
        )

    def test_pesquisa_youtube_com_sinonimo(self):
        self.assertEqual(
            self.motor.executar("busque música lo-fi no youtube"),
            "youtube:musica lo-fi",
        )

    def test_fechamento_de_programa_arbitrario_e_bloqueado(self):
        resposta = self.motor._cmd_sistema("fechar programa coisa-aleatoria")
        self.assertIn("Por segurança", resposta)

    def test_desligamento_exige_confirmacao_recente(self):
        resposta = self.motor._cmd_sistema("desligar computador")
        self.assertIn("confirmar desligar", resposta)

        resposta_sem_pedido = self.motor._confirmar_acao_sistema("reiniciar")
        self.assertIn("Não há pedido recente", resposta_sem_pedido)


if __name__ == "__main__":
    unittest.main()
