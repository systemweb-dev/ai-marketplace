<?php

namespace App\Api\Controllers;

use SysWeb\Controller;
use SysWeb\Request\Request;
use SysWeb\Sse\Channel;

final class EventController extends Controller
{
    public function stream(): void
    {
        $idUser = (int) Request::get('id_user');

        (new Channel())->listen(fn () => $this->response->sse(), "user.{$idUser}");
    }
}
