
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model

from .models import Categoria, Fornecedor, Produto
from .forms_produtos import ProdutoForm

class AuthenticatedTestCase(TestCase):
    """Classe base para testes que exigem usuário autenticado."""

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="usuario_teste",
            password="senha-teste-123"
        )

        self.client.force_login(self.user)


class EditarCategoriaTests(AuthenticatedTestCase):

    def setUp(self):
        super().setUp()

        self.categoria = Categoria.objects.create(
            nome="Eletrônicos",
            descricao="Produtos eletrônicos"
        )

    def test_abrir_pagina_edicao(self):
        resposta = self.client.get(
            reverse("editar_categoria", args=[self.categoria.id])
        )

        self.assertEqual(resposta.status_code, 200)

    def test_editar_categoria(self):
        resposta = self.client.post(
            reverse("editar_categoria", args=[self.categoria.id]),
            {
                "nome": "Informática",
                "descricao": "Produtos de informática"
            }
        )

        self.categoria.refresh_from_db()

        self.assertEqual(self.categoria.nome, "Informática")
        self.assertEqual(
            self.categoria.descricao,
            "Produtos de informática"
        )

        self.assertRedirects(
            resposta,
            reverse("listar_categorias")
        )

    def test_impedir_nome_duplicado(self):
        Categoria.objects.create(nome="Móveis")

        resposta = self.client.post(
            reverse("editar_categoria", args=[self.categoria.id]),
            {
                "nome": "Móveis",
                "descricao": "Nova descrição"
            }
        )

        self.assertEqual(resposta.status_code, 200)

        self.categoria.refresh_from_db()

        self.assertEqual(self.categoria.nome, "Eletrônicos")

    def test_impedir_nome_vazio(self):
        resposta = self.client.post(
            reverse("editar_categoria", args=[self.categoria.id]),
            {
                "nome": "",
                "descricao": "Descrição"
            }
        )

        self.assertEqual(resposta.status_code, 200)

        self.categoria.refresh_from_db()

        self.assertEqual(self.categoria.nome, "Eletrônicos")


class ExcluirCategoriaTests(AuthenticatedTestCase):

    def setUp(self):
        super().setUp()

        self.categoria = Categoria.objects.create(
            nome="Eletrônicos",
            descricao="Produtos eletrônicos"
        )

    def test_excluir_categoria_sem_produtos(self):
        resposta = self.client.post(
            reverse("excluir_categoria", args=[self.categoria.id])
        )

        self.assertRedirects(
            resposta,
            reverse("listar_categorias")
        )

        self.assertFalse(
            Categoria.objects.filter(id=self.categoria.id).exists()
        )

    def test_impedir_exclusao_categoria_com_produtos(self):
        fornecedor = Fornecedor.objects.create(
            nome="Fornecedor Teste"
        )

        Produto.objects.create(
            nome="Notebook",
            sku="NOTE-001",
            preco=Decimal("2500.00"),
            categoria=self.categoria,
            fornecedor=fornecedor,
        )

        resposta = self.client.post(
            reverse("excluir_categoria", args=[self.categoria.id])
        )

        self.assertEqual(resposta.status_code, 200)

        self.assertContains(
            resposta,
            "Não é possível excluir esta categoria"
        )

        self.assertTrue(
            Categoria.objects.filter(id=self.categoria.id).exists()
        )

    def test_get_nao_exclui_categoria(self):
        resposta = self.client.get(
            reverse("excluir_categoria", args=[self.categoria.id])
        )

        self.assertRedirects(
            resposta,
            reverse("listar_categorias")
        )

        self.assertTrue(
            Categoria.objects.filter(id=self.categoria.id).exists()
        )

    
class ListarCategoriasTests(AuthenticatedTestCase):

    def test_listar_categorias_com_itens(self):
        Categoria.objects.create(
            nome="Eletrônicos",
            descricao="Produtos eletrônicos"
        )

        resposta = self.client.get(reverse("listar_categorias"))

        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Eletrônicos")
        self.assertContains(resposta, "Produtos eletrônicos")

    def test_listar_categorias_vazio(self):
        resposta = self.client.get(reverse("listar_categorias"))

        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Nenhuma categoria cadastrada.")


class ExcluirFornecedorTests(AuthenticatedTestCase):

    def setUp(self):
        super().setUp()

        self.fornecedor = Fornecedor.objects.create(
            nome="Fornecedor Teste",
            email="teste@email.com",
            telefone="123456789",
            endereco="Rua de Teste"
        )

    def test_excluir_fornecedor_sem_produtos(self):
        response = self.client.post(
            reverse("excluir_fornecedor", args=[self.fornecedor.id])
        )

        self.assertFalse(
            Fornecedor.objects.filter(id=self.fornecedor.id).exists()
        )

        self.assertRedirects(
            response,
            reverse("listar_fornecedores")
        )

    def test_impedir_exclusao_de_fornecedor_com_produto(self):
        categoria = Categoria.objects.create(
            nome="Categoria Teste",
            descricao="Descrição de teste"
        )

        Produto.objects.create(
            nome="Produto Teste",
            sku="SKU-TESTE-001",
            descricao="Produto para teste",
            preco=Decimal("10.00"),
            quantidade_estoque=5,
            estoque_minimo=1,
            categoria=categoria,
            fornecedor=self.fornecedor
        )

        response = self.client.post(
            reverse("excluir_fornecedor", args=[self.fornecedor.id])
        )

        self.assertTrue(
            Fornecedor.objects.filter(id=self.fornecedor.id).exists()
        )

        self.assertContains(
            response,
            "Não é possível excluir este fornecedor"
        )

    def test_get_nao_exclui_fornecedor(self):
        response = self.client.get(
            reverse("excluir_fornecedor", args=[self.fornecedor.id])
        )

        self.assertTrue(
            Fornecedor.objects.filter(id=self.fornecedor.id).exists()
        )

        self.assertRedirects(
            response,
            reverse("listar_fornecedores")
        )


class ProtecaoAutenticacaoTests(TestCase):
    """Verifica se usuários anônimos são impedidos de acessar o estoque."""

    def setUp(self):
        self.categoria = Categoria.objects.create(
            nome="Categoria Proteção"
        )

        self.fornecedor = Fornecedor.objects.create(
            nome="Fornecedor Proteção"
        )

        self.produto = Produto.objects.create(
            nome="Produto Proteção",
            sku="PROT-001",
            preco=Decimal("100.00"),
            categoria=self.categoria,
            fornecedor=self.fornecedor
        )

    def test_usuario_anonimo_e_redirecionado_ao_login(self):
        urls_protegidas = [
            reverse("inicio"),
            reverse("listar_produtos"),
            reverse("listar_categorias"),
            reverse("listar_fornecedores"),
            reverse("cadastrar_produto"),
            reverse("cadastrar_categoria"),
            reverse("cadastrar_fornecedor"),
            reverse("editar_produto", args=[self.produto.id]),
            reverse("editar_categoria", args=[self.categoria.id]),
            reverse("editar_fornecedor", args=[self.fornecedor.id]),
            reverse("excluir_produto", args=[self.produto.id]),
            reverse("excluir_categoria", args=[self.categoria.id]),
            reverse("excluir_fornecedor", args=[self.fornecedor.id]),
        ]

        for url in urls_protegidas:
            with self.subTest(url=url):
                resposta = self.client.get(url)

                self.assertEqual(resposta.status_code, 302)
                self.assertTrue(
                    resposta.url.startswith(reverse("login"))
                )

class AutenticacaoViewsTests(TestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="usuario_login",
            password="senha-teste-123"
        )

    def test_pagina_login_carrega_corretamente(self):
        response = self.client.get(reverse("login"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "registration/login.html")

    def test_login_com_credenciais_validas(self):
        response = self.client.post(
            reverse("login"),
            {
                "username": "usuario_login",
                "password": "senha-teste-123",
            }
        )

        self.assertRedirects(response, reverse("inicio"))

    def test_login_com_credenciais_invalidas(self):
        response = self.client.post(
            reverse("login"),
            {
                "username": "usuario_login",
                "password": "senha-errada",
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "Usuário ou senha inválidos"
        )

    def test_logout_encerrra_sessao(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse("logout"))

        self.assertRedirects(response, reverse("login"))

        response = self.client.get(reverse("inicio"))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

class ProdutoFormTests(TestCase):

    def setUp(self):
        self.categoria = Categoria.objects.create(
            nome="Informática"
        )

        self.fornecedor = Fornecedor.objects.create(
            nome="Fornecedor de Teste"
        )

        self.dados_validos = {
            "nome": "Notebook",
            "sku": "NOTE-001",
            "descricao": "Notebook para testes",
            "preco": "2500.00",
            "quantidade_estoque": 10,
            "estoque_minimo": 2,
            "categoria": self.categoria.id,
            "fornecedor": self.fornecedor.id,
        }

    def test_formulario_com_dados_validos(self):
        form = ProdutoForm(data=self.dados_validos)

        self.assertTrue(form.is_valid())

    def test_impedir_preco_negativo(self):
        dados = self.dados_validos.copy()
        dados["preco"] = "-10.00"

        form = ProdutoForm(data=dados)

        self.assertFalse(form.is_valid())
        self.assertIn("preco", form.errors)

    def test_permitir_preco_zero(self):
        dados = self.dados_validos.copy()
        dados["preco"] = "0.00"

        form = ProdutoForm(data=dados)

        self.assertTrue(form.is_valid())

    def test_impedir_sku_duplicado(self):
        Produto.objects.create(
            nome="Produto Existente",
            sku="NOTE-001",
            preco=Decimal("100.00"),
            categoria=self.categoria,
            fornecedor=self.fornecedor,
        )

        form = ProdutoForm(data=self.dados_validos)

        self.assertFalse(form.is_valid())
        self.assertIn("sku", form.errors)

    def test_impedir_sku_duplicado_ignorando_maiusculas(self):
        Produto.objects.create(
            nome="Produto Existente",
            sku="NOTE-001",
            preco=Decimal("100.00"),
            categoria=self.categoria,
            fornecedor=self.fornecedor,
        )

        dados = self.dados_validos.copy()
        dados["sku"] = "note-001"

        form = ProdutoForm(data=dados)

        self.assertFalse(form.is_valid())

    def test_impedir_quantidade_negativa(self):
        dados = self.dados_validos.copy()
        dados["quantidade_estoque"] = -1

        form = ProdutoForm(data=dados)

        self.assertFalse(form.is_valid())

    def test_impedir_estoque_minimo_negativo(self):
        dados = self.dados_validos.copy()
        dados["estoque_minimo"] = -1

        form = ProdutoForm(data=dados)

        self.assertFalse(form.is_valid())

    def test_impedir_nome_vazio(self):
        dados = self.dados_validos.copy()
        dados["nome"] = ""

        form = ProdutoForm(data=dados)

        self.assertFalse(form.is_valid())
        self.assertIn("nome", form.errors)

from .forms_fornecedores import FornecedorForm


class FornecedorFormTests(TestCase):

    def test_cadastro_com_cnpj_valido(self):
        form = FornecedorForm(data={
            "nome": "Fornecedor Teste",
            "cnpj": "11222333000181",
            "email": "teste@email.com",
            "telefone": "84999999999",
            "endereco": "Rua de Teste",
        })

        self.assertTrue(form.is_valid(), form.errors)

    def test_impedir_cnpj_com_quantidade_incorreta(self):
        form = FornecedorForm(data={
            "nome": "Fornecedor Teste",
            "cnpj": "123456",
        })

        self.assertFalse(form.is_valid())
        self.assertIn("cnpj", form.errors)

    def test_impedir_cnpj_com_numeros_repetidos(self):
        form = FornecedorForm(data={
            "nome": "Fornecedor Teste",
            "cnpj": "11111111111111",
        })

        self.assertFalse(form.is_valid())
        self.assertIn("cnpj", form.errors)

    def test_impedir_cnpj_com_digitos_verificadores_invalidos(self):
        form = FornecedorForm(data={
            "nome": "Fornecedor Teste",
            "cnpj": "11222333000180",
        })

        self.assertFalse(form.is_valid())
        self.assertIn("cnpj", form.errors)

    def test_permitir_cadastro_sem_cnpj(self):
        form = FornecedorForm(data={
            "nome": "Fornecedor Sem CNPJ",
            "cnpj": "",
        })

        self.assertTrue(form.is_valid(), form.errors)

    def test_impedir_nome_vazio(self):
        form = FornecedorForm(data={
            "nome": "",
            "cnpj": "",
        })

        self.assertFalse(form.is_valid())
        self.assertIn("nome", form.errors)

    def test_impedir_cnpj_duplicado(self):
        Fornecedor.objects.create(
            nome="Fornecedor Existente",
            cnpj="11222333000181",
        )

        form = FornecedorForm(data={
            "nome": "Outro Fornecedor",
            "cnpj": "11222333000181",
        })

        self.assertFalse(form.is_valid())
        self.assertIn("cnpj", form.errors)

class CategoriaCadastroTests(AuthenticatedTestCase):

    def test_cadastrar_categoria_com_dados_validos(self):
        resposta = self.client.post(
            reverse("cadastrar_categoria"),
            {
                "nome": "Móveis",
                "descricao": "Móveis para escritório",
            }
        )

        self.assertRedirects(
            resposta,
            reverse("listar_categorias")
        )

        self.assertTrue(
            Categoria.objects.filter(nome="Móveis").exists()
        )

    def test_impedir_cadastro_com_nome_vazio(self):
        resposta = self.client.post(
            reverse("cadastrar_categoria"),
            {
                "nome": "",
                "descricao": "Descrição",
            }
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertContains(
            resposta,
            "O nome da categoria é obrigatório."
        )

    def test_impedir_categoria_com_nome_duplicado(self):
        Categoria.objects.create(nome="Eletrônicos")

        resposta = self.client.post(
            reverse("cadastrar_categoria"),
            {
                "nome": "Eletrônicos",
                "descricao": "Outra descrição",
            }
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertContains(
            resposta,
            "Já existe uma categoria com esse nome."
        )

    def test_impedir_duplicidade_ignorando_maiusculas(self):
        Categoria.objects.create(nome="Eletrônicos")

        resposta = self.client.post(
            reverse("cadastrar_categoria"),
            {
                "nome": "ELETRÔNICOS",
                "descricao": "Outra descrição",
            }
        )

        self.assertEqual(resposta.status_code, 200)

        self.assertEqual(
            Categoria.objects.filter(
                nome__iexact="Eletrônicos"
            ).count(),
            1
        )
