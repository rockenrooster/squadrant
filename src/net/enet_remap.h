/* Forced include for ENet's protocol sources (host.c, protocol.c, peer.c, packet.c, list.c, callbacks.c,
 * compress.c; CMakeLists.txt): their socket and clock calls go to SQUADRANT's datagram layer (src/net/wire.cpp),
 * which puts the network condition simulator and the in-process loopback network under ENet and gives the
 * loopback soak a simulated clock. ENet's own unix.c / win32.c are compiled without this and keep the real
 * functions, which the datagram layer calls for UDP sockets. */
#ifndef SQ_ENET_REMAP_H
#define SQ_ENET_REMAP_H
#define enet_socket_create sq_enet_socket_create
#define enet_socket_bind sq_enet_socket_bind
#define enet_socket_get_address sq_enet_socket_get_address
#define enet_socket_set_option sq_enet_socket_set_option
#define enet_socket_destroy sq_enet_socket_destroy
#define enet_socket_send sq_enet_socket_send
#define enet_socket_receive sq_enet_socket_receive
#define enet_socket_wait sq_enet_socket_wait
#define enet_time_get sq_enet_time_get
#endif
