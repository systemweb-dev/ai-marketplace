<?php

// Config da skill: o projeto não guarda cópia. Os fixers vêm desta pasta; os arquivos, do diretório de onde o
// formatar.sh roda, que é a raiz do projeto.
require_once __DIR__ . '/Fixers.php';

$finder = PhpCsFixer\Finder::create()
    ->in(getcwd())
    ->exclude(['vendor', 'node_modules', 'storage', 'tools'])
    ->name('*.php');

return (new PhpCsFixer\Config())
    ->registerCustomFixers(Systemweb\CsFixer\Fixers::all())
    ->setLineEnding("\n")
    ->setIndent('    ')
    ->setRules([
        '@PSR12' => true,
        'control_structure_braces' => true,
        'single_line_empty_body' => true,
        // Classe sempre no `use`, nunca com o caminho completo no meio do código (inclusive as nativas, como Throwable).
        'fully_qualified_strict_types' => ['import_symbols' => true],
        'global_namespace_import' => ['import_classes' => true, 'import_constants' => null, 'import_functions' => null],
        'ordered_imports' => ['sort_algorithm' => 'alpha'],
        'blank_line_before_statement' => ['statements' => ['if', 'foreach', 'for', 'while', 'switch', 'try', 'return']],
        'Systemweb/no_space_after_control_keyword' => true,
        'Systemweb/no_space_before_control_brace' => true,
        'Systemweb/blank_line_after_block' => true,
    ])
    ->setFinder($finder);
