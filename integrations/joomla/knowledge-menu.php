<?php
// Install the additive knowledge link in an existing Joomla site. Run only from the CLI.
use Joomla\CMS\Factory;
use Joomla\CMS\Table\Menu;
use Joomla\Database\DatabaseInterface;
if (PHP_SAPI !== 'cli' || $argc !== 4) exit(2);
[$script, $site, $url, $mode] = $argv;
if (!in_array($mode, ['--stage', '--apply', '--inspect'], true) ||
    !preg_match('~^/(?:[a-zA-Z0-9_-]+/)*media/dragonhydra-knowledge-060(?:-[a-z0-9]{1,16})?/knowledge\.html$~D', $url)) exit(2);
define('_JEXEC', 1);
define('JPATH_BASE', realpath($site));
require JPATH_BASE.'/includes/defines.php';
require JPATH_BASE.'/includes/framework.php';
$c = Factory::getContainer();
$c->alias('session','session.cli')->alias('JSession','session.cli')->alias(Joomla\CMS\Session\Session::class,'session.cli')
  ->alias(Joomla\Session\Session::class,'session.cli')->alias(Joomla\Session\SessionInterface::class,'session.cli');
Factory::$application = $c->get(Joomla\Console\Application::class);
$db = $c->get(DatabaseInterface::class);
$alias = 'universal-knowledge-evolution';
$title = 'UNIVERSAL KNOWLEDGE EVOLUTION';
try {
    if ($mode === '--stage') {
        // Connection-local shadow of the menu. The permanent table is read only here.
        foreach (['CREATE TEMPORARY TABLE dh_014_menu_seed LIKE #__menu',
                  'INSERT INTO dh_014_menu_seed SELECT * FROM #__menu',
                  'CREATE TEMPORARY TABLE #__menu LIKE dh_014_menu_seed',
                  'INSERT INTO #__menu SELECT * FROM dh_014_menu_seed'] as $sql) $db->setQuery($sql)->execute();
    }
    $db->transactionStart();
    $query='SELECT id,title,link,published,menutype FROM #__menu WHERE client_id=0 AND alias='.$db->quote($alias);
    $before=(int)$db->setQuery('SELECT COUNT(*) FROM #__menu')->loadResult();
    $previous=$db->setQuery($query)->loadObject();
    if ($previous && ($previous->link !== $url || $previous->title !== $title || !(int)$previous->published)) throw new RuntimeException('Menu alias collision');
    if (!$previous && $mode !== '--inspect') {
        $type=$db->setQuery("SELECT menutype FROM #__menu WHERE client_id=0 AND published=1 AND alias='autonomous-intelligence-missions' ORDER BY id LIMIT 1")->loadResult()
           ?: $db->setQuery('SELECT menutype FROM #__menu WHERE client_id=0 AND published=1 AND home=1 ORDER BY id LIMIT 1')->loadResult();
        if (!$type) throw new RuntimeException('Active site menu unavailable');
        $menu=new Menu($db);
        $menu->setLocation(1,'last-child');
        $data=['title'=>$title,'alias'=>$alias,'menutype'=>$type,'link'=>$url,'type'=>'url','component_id'=>0,'published'=>1,'access'=>1,
               'language'=>'*','client_id'=>0,'parent_id'=>1,'home'=>0,'params'=>'{}','img'=>'','browserNav'=>0];
        if (!$menu->bind($data)||!$menu->check()||!$menu->store()||!$menu->rebuildPath($menu->id)) throw new RuntimeException('Joomla menu validation failed');
    }
    $record=$db->setQuery($query)->loadObject();
    $after=(int)$db->setQuery('SELECT COUNT(*) FROM #__menu')->loadResult();
    if ($after!==$before+(!$previous && $mode!=='--inspect'?1:0)) throw new RuntimeException('Menu count changed during installation');
    $db->transactionCommit();
    echo json_encode(['mode'=>$mode,'item'=>$record,'added'=>$after-$before],JSON_THROW_ON_ERROR);
} catch (Throwable $e) {
    try { $db->transactionRollback(); } catch (Throwable $ignored) {}
    fwrite(STDERR, 'Menu operation failed ('.get_class($e).').'.PHP_EOL);
    exit(1);
}
