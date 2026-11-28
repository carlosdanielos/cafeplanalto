import http from 'k6/http';
import { check } from 'k6';

const BASE_URL = 'http://loja.cafeplanalto.lab';

export const options = {
    scenarios: {
        clientes: {
            executor: 'constant-arrival-rate',
            rate: 10,
            timeUnit: '1s',
            duration: '10m',

            preAllocatedVUs: 20,
            maxVUs: 80,

            gracefulStop: '5s',
        },
    },

    discardResponseBodies: true,

    noConnectionReuse: true,

    dns: {
        ttl: '0',
        select: 'first',
        policy: 'onlyIPv4',
    },
};

export default function () {
    if (Math.random() < 0.8) {
        const resposta = http.get(
            BASE_URL + '/produtos',
            {
                timeout: '4s',
                tags: { operacao: 'catalogo' },
            }
        );

        check(resposta, {
            'catalogo HTTP 200':
                (r) => r.status === 200,
        });

    } else {
        const pedido = JSON.stringify({
            produto_id:
                Math.floor(Math.random() * 5) + 1,

            quantidade:
                Math.floor(Math.random() * 3) + 1,
        });

        const resposta = http.post(
            BASE_URL + '/pedidos',
            pedido,
            {
                headers: {
                    'Content-Type': 'application/json',
                },

                timeout: '4s',

                tags: { operacao: 'pedido' },
            }
        );

        check(resposta, {
            'pedido HTTP 201':
                (r) => r.status === 201,
        });
    }
}
