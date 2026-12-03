'use strict';
// SPDX-License-Identifier: Apache-2.0

'require view';
'require form';
'require rpc';
'require validation';

const getHostHints = rpc.declare({
	object: 'luci-rpc',
	method: 'getHostHints',
	expect: { '': {} }
});

const sectionId = 'mac_access';

function isUnicastMac(value) {
	return /^[0-9a-f][02468ace](:[0-9a-f]{2}){5}$/i.test(value) &&
		value !== '00:00:00:00:00:00';
}

function addPolicy(section, tab, hostHints) {
	const enabled = section.taboption(tab, form.Flag, `${tab}_enabled`, _('Enable'));
	enabled.default = enabled.disabled;
	enabled.rmempty = false;

	const allowed = section.taboption(tab, form.DynamicList, `${tab}_mac`, _('Allowed MAC addresses'));
	allowed.placeholder = '02:11:22:33:44:55';
	allowed.validate = (sectionId, value) => isUnicastMac(value) || _('Enter a unicast MAC address.');

	for (const [rawMac, host] of Object.entries(hostHints)) {
		const mac = rawMac.toLowerCase();
		if (isUnicastMac(mac))
			allowed.value(mac, host?.name ? E('span', {}, [mac, ` (${host.name})`]) : mac);
	}

	return { enabled, allowed };
}

return view.extend({
	load() {
		return L.resolveDefault(getHostHints(), {});
	},

	render(hostHints) {
		const map = new form.Map('firewall', _('MAC Access Control'));
		const section = map.section(form.NamedSection, sectionId, 'mac_access');

		section.tab('admin', _('Router web administration'),
			_('Applies to HTTP and HTTPS on this router. Add the MAC address of the device you are using before enabling.'));
		section.tab('upstream', _('Upstream device'),
			_('Applies to IPv4 traffic routed through this device to the configured address, including direct DNS requests.'));

		const admin = addPolicy(section, 'admin', hostHints);
		const upstreamIp = section.taboption('upstream', form.Value, 'upstream_ip', _('Upstream IPv4 address'));
		upstreamIp.default = '192.168.1.1';
		upstreamIp.validate = (sectionId, value) => validation.parseIPv4(value)?.join('.') === value ||
			_('Enter a single IPv4 address in dotted-decimal notation.');
		const upstream = addPolicy(section, 'upstream', hostHints);

		const ports = section.taboption('admin', form.DynamicList, 'admin_extra_port', _('Additional web ports'),
			_('TCP ports 80 and 443 are included by default. Add any custom web management ports here.'));
		ports.placeholder = '8443';
		ports.datatype = 'and(uinteger,range(1,65535))';

		const parse = section.parse.bind(section);
		section.parse = function() {
			for (const { enabled, allowed } of [admin, upstream]) {
				if (enabled.formvalue(sectionId) === enabled.enabled &&
				    !L.toArray(allowed.formvalue(sectionId)).some(isUnicastMac))
					return Promise.reject(new Error(_('Add at least one valid MAC address to each enabled allowlist.')));
			}
			return parse();
		};

		return map.render();
	}
});
