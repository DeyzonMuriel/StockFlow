
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model

from .models import Categoria, Fornecedor, Produto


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

class ProdutoViewsTests(AuthenticatedTestCase):

    def setUp(self):
        super().setUp()

        self.categoria = Categoria.objects.create(
            nome="Informática"
        )

        self.fornecedor = Fornecedor.objects.create(
            nome="Fornecedor Teste"
        )

        self.dados_produto = {
            "nome": "Notebook",
            "sku": "NOTE-001",
            "descricao": "Notebook para testes",
            "preco": "2500.00",
            "quantidade_estoque": 10,
            "estoque_minimo": 2,
            "categoria": self.categoria.id,
            "fornecedor": self.fornecedor.id,
        }

    def test_cadastrar_produto_com_dados_validos(self):
        resposta = self.client.post(
            reverse("cadastrar_produto"),
            self.dados_produto
        )

        self.assertRedirects(
            resposta,
            reverse("listar_produtos")
        )

        self.assertTrue(
            Produto.objects.filter(sku="NOTE-001").exists()
        )

    def test_abrir_pagina_edicao_produto(self):
        produto = Produto.objects.create(
            nome="Mouse",
            sku="MOUSE-001",
            preco=Decimal("50.00"),
            categoria=self.categoria,
            fornecedor=self.fornecedor,
        )

        resposta = self.client.get(
            reverse("editar_produto", args=[produto.id])
        )

        self.assertEqual(resposta.status_code, 200)

    def test_editar_produto(self):
        produto = Produto.objects.create(
            nome="Mouse",
            sku="MOUSE-001",
            preco=Decimal("50.00"),
            categoria=self.categoria,
            fornecedor=self.fornecedor,
        )

        dados = self.dados_produto.copy()
        dados["sku"] = "MOUSE-002"

        resposta = self.client.post(
            reverse("editar_produto", args=[produto.id]),
            dados
        )

        produto.refresh_from_db()

        self.assertEqual(produto.nome, "Notebook")
        self.assertEqual(produto.sku, "MOUSE-002")

        self.assertRedirects(
            resposta,
            reverse("listar_produtos")
        )

    def test_excluir_produto(self):
        produto = Produto.objects.create(
            nome="Mouse",
            sku="MOUSE-001",
            preco=Decimal("50.00"),
            categoria=self.categoria,
            fornecedor=self.fornecedor,
        )

        resposta = self.client.post(
            reverse("excluir_produto", args=[produto.id])
        )

        self.assertFalse(
            Produto.objects.filter(id=produto.id).exists()
        )

        self.assertRedirects(
            resposta,
            reverse("listar_produtos")
        )

    def test_get_nao_exclui_produto(self):
        produto = Produto.objects.create(
            nome="Mouse",
            sku="MOUSE-001",
            preco=Decimal("50.00"),
            categoria=self.categoria,
            fornecedor=self.fornecedor,
        )

        resposta = self.client.get(
            reverse("excluir_produto", args=[produto.id])
        )

        self.assertTrue(
            Produto.objects.filter(id=produto.id).exists()
        )

        self.assertRedirects(
            resposta,
            reverse("listar_produtos")
        )

class FornecedorViewsTests(AuthenticatedTestCase):

    def setUp(self):
        super().setUp()

        self.fornecedor = Fornecedor.objects.create(
            nome="Fornecedor Original",
            cnpj="11222333000181",
            email="original@email.com",
            telefone="123456789",
            endereco="Rua Original"
        )

        self.dados_fornecedor = {
            "nome": "Novo Fornecedor",
            "cnpj": "",
            "email": "novo@email.com",
            "telefone": "987654321",
            "endereco": "Rua Nova"
        }

    def test_cadastrar_fornecedor_com_dados_validos(self):
        resposta = self.client.post(
            reverse("cadastrar_fornecedor"),
            self.dados_fornecedor
        )

        self.assertRedirects(
            resposta,
            reverse("listar_fornecedores")
        )

        self.assertTrue(
            Fornecedor.objects.filter(
                nome="Novo Fornecedor"
            ).exists()
        )

    def test_abrir_pagina_edicao_fornecedor(self):
        resposta = self.client.get(
            reverse(
                "editar_fornecedor",
                args=[self.fornecedor.id]
            )
        )

        self.assertEqual(resposta.status_code, 200)

    def test_editar_fornecedor(self):
        dados = self.dados_fornecedor.copy()
        dados["nome"] = "Fornecedor Atualizado"
        dados["cnpj"] = self.fornecedor.cnpj

        resposta = self.client.post(
            reverse(
                "editar_fornecedor",
                args=[self.fornecedor.id]
            ),
            dados
        )

        self.fornecedor.refresh_from_db()

        self.assertEqual(
            self.fornecedor.nome,
            "Fornecedor Atualizado"
        )

        self.assertEqual(
            self.fornecedor.email,
            "novo@email.com"
        )

        self.assertRedirects(
            resposta,
            reverse("listar_fornecedores")
        )

    def test_impedir_cadastro_com_cnpj_duplicado(self):
        dados = self.dados_fornecedor.copy()
        dados["cnpj"] = self.fornecedor.cnpj

        resposta = self.client.post(
            reverse("cadastrar_fornecedor"),
            dados
        )

        self.assertEqual(resposta.status_code, 200)

        self.assertEqual(
            Fornecedor.objects.filter(
                cnpj=self.fornecedor.cnpj
            ).count(),
            1
        )

class ListagensDashboardTests(AuthenticatedTestCase):

    def setUp(self):
        super().setUp()

        self.categoria = Categoria.objects.create(
            nome="Informática"
        )

        self.fornecedor = Fornecedor.objects.create(
            nome="Fornecedor Teste"
        )

        self.produto = Produto.objects.create(
            nome="Notebook",
            sku="NOTE-DASH-001",
            preco=Decimal("2500.00"),
            quantidade_estoque=2,
            estoque_minimo=5,
            categoria=self.categoria,
            fornecedor=self.fornecedor
        )

    def test_dashboard_carrega_corretamente(self):
        resposta = self.client.get(reverse("inicio"))

        self.assertEqual(resposta.status_code, 200)
        self.assertTemplateUsed(resposta, "estoque/inicio.html")

    def test_dashboard_apresenta_indicadores_corretos(self):
        resposta = self.client.get(reverse("inicio"))

        self.assertEqual(resposta.context["produtos_total"], 1)
        self.assertEqual(resposta.context["categorias_total"], 1)
        self.assertEqual(resposta.context["fornecedores_total"], 1)
        self.assertEqual(resposta.context["estoque_baixo_total"], 1)

    def test_listagem_produtos_carrega_corretamente(self):
        resposta = self.client.get(reverse("listar_produtos"))

        self.assertEqual(resposta.status_code, 200)
        self.assertTemplateUsed(resposta, "estoque/produtos.html")
        self.assertContains(resposta, "Notebook")

    def test_listagem_categorias_carrega_corretamente(self):
        resposta = self.client.get(reverse("listar_categorias"))

        self.assertEqual(resposta.status_code, 200)
        self.assertTemplateUsed(resposta, "estoque/categorias.html")
        self.assertContains(resposta, "Informática")

    def test_listagem_fornecedores_carrega_corretamente(self):
        resposta = self.client.get(reverse("listar_fornecedores"))

        self.assertEqual(resposta.status_code, 200)
        self.assertTemplateUsed(resposta, "estoque/fornecedores.html")
        self.assertContains(resposta, "Fornecedor Teste")
