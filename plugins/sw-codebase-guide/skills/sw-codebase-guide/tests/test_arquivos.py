from lib.arquivos import ler, ler_um, tipo_de
from lib.tree import varrer


def test_php_le_heranca_comentario_e_metodos_publicos_com_linha():
    # Arrange
    texto = ('<?php\nnamespace App\\Models;\n\n/**\n * Empresa cliente do escritório.\n'
             ' * @package App\n */\nclass Empresa extends Model implements \\X\\Auditavel\n{\n'
             '    public function __construct() {}\n    public function cliente() {}\n'
             '    private function interno() {}\n    public static function buscar() {}\n}\n')
    # Act
    f = ler_um(texto, 'php')
    # Assert
    assert f['extends'] == 'Model' and f['implements'] == ['Auditavel']
    assert f['doc'] == 'Empresa cliente do escritório.'
    assert f['metodos'] == [['cliente', 11], ['buscar', 13]]
    assert f['so_estaticos'] is False


def test_classe_so_com_metodos_estaticos():
    # Arrange
    texto = '<?php\nclass Helper {\n public static function a() {}\n public static function b() {}\n}\n'
    # Act / Assert
    assert ler_um(texto, 'php')['so_estaticos'] is True


def test_tipo_pelo_sufixo_e_depois_pela_pasta():
    # Act / Assert
    assert tipo_de('app/Admin/Controllers/CompaniesController.php') == 'controller'
    assert tipo_de('middleware/Validator/X/EditMiddleware.php') == 'middleware'
    assert tipo_de('app/Core/Models/Empresa.php') == 'model'
    assert tipo_de('src/util/formata.py') == 'arquivo'


def test_ler_pula_teste_e_gerado(tmp_path):
    # Arrange
    (tmp_path / 'app').mkdir()
    (tmp_path / 'app' / 'pedido.py').write_text('class Pedido:\n    """Um pedido."""\n    def total(self): pass\n')
    (tmp_path / 'tests').mkdir()
    (tmp_path / 'tests' / 'test_pedido.py').write_text('def test_x(): pass\n')
    (tmp_path / 'app' / 'bundle.min.js').write_text('x')
    # Act
    fichas = ler(tmp_path, varrer(tmp_path))
    # Assert
    assert list(fichas) == ['app/pedido.py']
    assert fichas['app/pedido.py']['doc'] == 'Um pedido.'
    assert fichas['app/pedido.py']['metodos'] == [['total', 3]]



def test_comentario_de_classe_com_segredo_sai_mascarado():
    # Arrange — o `doc` vai para o inventário e o painel: texto do projeto sem máscara
    from lib.arquivos import ler_um
    texto = "<?php\n/**\n * Cliente da API. token=abc123segredo\n */\nclass Cliente {}\n"
    # Act
    ficha = ler_um(texto, 'php')
    # Assert
    assert 'abc123segredo' not in ficha['doc'] and ficha['doc'].startswith('Cliente da API.')
