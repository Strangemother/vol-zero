# Honey Store

> The Honey Store records incoming requests on many ports as a Store front for many honey-pots.

The idea bridges honet-pots and a persistent record of access attempts incoming ports.
Coupling this with an API, a client may asses the best ports/ips/url-patterns to block
in a deployed application.

## How it works

Functionally this is a 'sentry' deployed on the internet. All ports are monitored for requests,
and stored to an off-client database. Kubernetes would be perfect in this case, where each ingress client
may arbitrarily die.

Some ports of main interest:

    80, 21, 22, 8000

    SSL, HTTP[S], WS, company specific (e.g. grafana)


## An example.

As an example, I opened a microsite on port "80" - Internally I ported that to `8000`
Wiithin <10 minutes I recieved hits:

    $ py -m http.server -b 0.0.0.0
    Serving HTTP on 0.0.0.0 port 8000 (http://0.0.0.0:8000/) ...

    209.141.52.239 - - [27/Feb/2022 14:51:50] code 404, message File not found
    209.141.52.239 - - [27/Feb/2022 14:51:50] "GET http://82.27.24.38:80/pma/scripts/setup.php HTTP/1.0" 404 -
    45.137.23.152 - - [27/Feb/2022 15:23:33] "GET / HTTP/1.1" 200 -
    157.245.70.127 - - [27/Feb/2022 15:39:34] code 404, message File not found
    157.245.70.127 - - [27/Feb/2022 15:39:34] "GET /ab2g HTTP/1.1" 404 -
    157.245.70.127 - - [27/Feb/2022 15:39:34] code 404, message File not found
    157.245.70.127 - - [27/Feb/2022 15:39:34] "GET /ab2h HTTP/1.1" 404 -
    194.31.98.144 - - [27/Feb/2022 16:45:24] "GET / HTTP/1.1" 200 -
    194.31.98.144 - - [27/Feb/2022 16:45:27] code 501, message Unsupported method ('POST')
    194.31.98.144 - - [27/Feb/2022 16:45:27] "POST /HNAP1/ HTTP/1.1" 501 -
    205.185.125.167 - - [27/Feb/2022 16:46:52] code 404, message File not found
    205.185.125.167 - - [27/Feb/2022 16:46:52] "GET http://82.27.24.38:80/pma/scripts/setup.php HTTP/1.0" 404 -
    45.137.23.152 - - [27/Feb/2022 17:20:50] code 404, message File not found
    45.137.23.152 - - [27/Feb/2022 17:20:50] "GET /dispatch.asp HTTP/1.1" 404 -
    222.137.136.193 - - [27/Feb/2022 17:30:47] code 404, message File not found
    222.137.136.193 - - [27/Feb/2022 17:30:47] "GET /boaform/admin/formLogin?username=admin&psd=admin HTTP/1.0" 404 -

None of them I wanted. However we now have a nice clear indicator of current _IPS_ and request types we should ban.
Through an API, A single request:


    # 209.141.52.239 - - [27/Feb/2022 14:51:50] "GET http://82.27.24.38:80/pma/scripts/setup.php HTTP/1.0" 404 -

    {
        origin_ip: 209.141.52.239
        request_type: GET
        request: http://82.27.24.38:80/pma/scripts/setup.php
        attempts: 2
        timestamps: [
            27/Feb/2022 14:51:50
            27/Feb/2022 16:46:52
        ]
    }

## Notes

Noting this open server was a standard (directory list) micro webite, There wasn't much indexing and data reading.
For example, I had a 'readme.txt' within the open directory. No attempts were made to access it.

+ This tells me these are (pre) finger bots, and likely alert a client to continue if successful.
+ It would be good to see what failure a bot is attempting. Such as - who is `/boaform/admin` or `/ab2h`.


## Extended ideas.

To leverage _what's_ attempting we could serve poision-pills back to the client. In an example where an illicite push occured;

+ We can sandbox the attempt, download the application and analyse.
+ Collecting the `php` and other execution requests and reading

To return poison-pills would be a case of service a dial-back script to the end user (executed upon a potential run).
Or some other ping-back option. Through this we could gain real telemetry on execution owners.

Given this is a more-offensive strategy to the defensive logging; this should a be "honey badger" - the angry extension to the honey pot.