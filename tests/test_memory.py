import tempfile
import unittest
from pathlib import Path

from jarvis.memory import store as memory_store
from jarvis.memory.store import GerenciadorMemoria


class GerenciadorMemoriaTest(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.memoria_path = Path(self.tmpdir.name) / "memoria.json"
        self.original_file = memory_store.MEMORIA_FILE
        memory_store.MEMORIA_FILE = self.memoria_path

    def tearDown(self):
        memory_store.MEMORIA_FILE = self.original_file
        self.tmpdir.cleanup()

    def test_extrai_nome_estruturado(self):
        memoria = GerenciadorMemoria(lambda *args: None)
        memoria.tentar_extrair("meu nome é Cauã")

        self.assertEqual(memoria.fatos, [{"tipo": "nome", "valor": "Cauã"}])
        self.assertEqual(memoria.listar_fatos(), ["nome: Cauã"])

    def test_respeita_pedido_para_nao_memorizar(self):
        memoria = GerenciadorMemoria(lambda *args: None)
        memoria.tentar_extrair("eu gosto de xadrez, não memorize")

        self.assertEqual(memoria.fatos, [])

    def test_carrega_formato_antigo(self):
        self.memoria_path.write_text(
            '{"fatos": ["Usuário disse: eu gosto de Python"]}',
            encoding="utf-8",
        )

        memoria = GerenciadorMemoria(lambda *args: None)

        self.assertEqual(
            memoria.fatos,
            [{"tipo": "observação", "valor": "Usuário disse: eu gosto de Python"}],
        )


if __name__ == "__main__":
    unittest.main()
