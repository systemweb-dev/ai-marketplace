<?php

namespace App\LogicApp\Services\Customer;

use App\LogicApp\Models\Customer;

final class CustomerWelcomeService
{
    public static function send(Customer $customer): void
    {
        $mail = new \SendGrid\Mail\Mail();
        $mail->setFrom(sw_config('sendgrid')['from']);
        $mail->addTo($customer->email);
        $mail->setSubject('Bem-vindo');
        $mail->addContent('text/plain', "Olá, {$customer->name}");

        (new \SendGrid(sw_config('sendgrid')['key']))->send($mail);
    }
}
