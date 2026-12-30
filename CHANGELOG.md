# [2026.12.30](https://github.com/sandialabs/sceptre-phenix-apps/compare/v2026.10.30...v2026.12.30) - 2026-12-30

### 🚀 Features

- _(otsim)_ add support for mixed serial and TCP RTUs [_(8bc7ac5)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/8bc7ac5a20f6709d65d2c6c8ade985e86f8d4d44) ([PR 256](https://github.com/sandialabs/sceptre-phenix-apps/pull/256))

- _(ot-sim)_ write a list of the DNP3 points [_(b6fc900)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/b6fc900b8b7555a2425dee7030874c4a22fa618e) ([PR 260](https://github.com/sandialabs/sceptre-phenix-apps/pull/260))

- _(scorch)_ use the new minimega capture commands [_(5f64ab1)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/5f64ab11892f5cd59700a51eac8fdbd105a8e110) ([PR 214](https://github.com/sandialabs/sceptre-phenix-apps/pull/214))

- _(otsim)_ support HELICS vector variables with one register per phase [_(a2a2ea4)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/a2a2ea4015c93afbde23ebca7661be38f954d692) ([PR 124](https://github.com/sandialabs/sceptre-phenix-apps/pull/124))

- _(otsim)_ pass HELICS step time and full status steps to the I/O module [_(78232e5)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/78232e5d99079691a0276e6225c8e6e0190fa752) ([PR 229](https://github.com/sandialabs/sceptre-phenix-apps/pull/229))

- _(apps)_ accept the post-launch stage [_(011cc68)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/011cc68d7f5e327a95452cec177e439995f368a5) ([PR 251](https://github.com/sandialabs/sceptre-phenix-apps/pull/251))

- _(helics)_ add dynamic and disconnect broker flags [_(1af77e1)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/1af77e17c41a294ef9c09db0561333277b79598c) ([PR 244](https://github.com/sandialabs/sceptre-phenix-apps/pull/244))

- _(otsim)_ add serial configuration generation for DNP3 and Modbus [_(6d2152b)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/6d2152b6c039095aafb8db7df6eaad51014a6acc) ([PR 250](https://github.com/sandialabs/sceptre-phenix-apps/pull/250))

- _(nsm)_ add an app that configures Malcolm and parseus on kali-purple VMs [_(2beb322)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/2beb32256b81178185451ca51abbd6d0997032f6) ([PR 237](https://github.com/sandialabs/sceptre-phenix-apps/pull/237))

- _(otsim)_ add optional reconnectable and reentrant helics settings [_(e1b8270)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/e1b82709d722b6c553938cad5cb5e44768517c4c) ([PR 233](https://github.com/sandialabs/sceptre-phenix-apps/pull/233))

- _(sceptre)_ add the alert device type for provider status flags [_(c5944aa)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/c5944aa521344d4b15feae3b66860a95a118fda9) ([PR 245](https://github.com/sandialabs/sceptre-phenix-apps/pull/245))

- _(cc)_ add a stream method to recv [_(2117be4)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/2117be41e83daea5d91328802cc06c79990c494d) ([PR 226](https://github.com/sandialabs/sceptre-phenix-apps/pull/226))

- _(mirror)_ allow configured tap names [_(1b2845e)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/1b2845ef81c3fc83bd0c5b9c6fcda5ac90bf9bcd) ([PR 228](https://github.com/sandialabs/sceptre-phenix-apps/pull/228))

- _(harden)_ harden app [_(4d1855b)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/4d1855b02fcbc8e730293ce54429422457a7c6b4) ([PR 219](https://github.com/sandialabs/sceptre-phenix-apps/pull/219))

- _(sceptre)_ start ferrofire RTU images selected by firmware metadata [_(6c7d867)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/6c7d867e5b2421fd19d8ac0d268a0febc671531d) ([PR 218](https://github.com/sandialabs/sceptre-phenix-apps/pull/218))

- _(sceptre)_ add ferrofire simulator type [_(6ce9fc4)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/6ce9fc482699ef6597eedc2d8b4ae3f6bbc95c85) ([PR 217](https://github.com/sandialabs/sceptre-phenix-apps/pull/217))

- _(cc)_ validate component metadata with a pydantic model [_(7c2b286)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/7c2b286fab6511ceeea8c414a065c5f55296834f) ([PR 209](https://github.com/sandialabs/sceptre-phenix-apps/pull/209))

- _(trafficgen)_ validate component metadata with a pydantic model [_(ab9d869)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/ab9d869206689a6bc183a0b1e079c3bb40ef34ed) ([PR 206](https://github.com/sandialabs/sceptre-phenix-apps/pull/206))

- _(opcexport)_ validate component metadata with a pydantic model [_(464c655)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/464c6550c91cba3f7d964636752d1679d633fdb6) ([PR 205](https://github.com/sandialabs/sceptre-phenix-apps/pull/205))

- _(snort)_ validate component metadata with a pydantic model [_(18206a8)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/18206a86d946be66fd91e922755ef41f52c1a168) ([PR 204](https://github.com/sandialabs/sceptre-phenix-apps/pull/204))

- _(ettercap)_ validate component metadata with a pydantic model [_(0ce5a18)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/0ce5a186d845ca0ef39b7ed70750ab66283374ea) ([PR 203](https://github.com/sandialabs/sceptre-phenix-apps/pull/203))

- _(sceptre)_ add speedgoat provider [_(0538372)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/05383721f8c1083f735ee6fc8fbb2e6bd42da4d5) ([PR 216](https://github.com/sandialabs/sceptre-phenix-apps/pull/216))

- _(art)_ validate component metadata with a pydantic model [_(b00e296)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/b00e29607b9c140e9045be1856b4eccaa7f8e1b8) ([PR 208](https://github.com/sandialabs/sceptre-phenix-apps/pull/208))

- _(caldera)_ validate component metadata with a pydantic model [_(9864f10)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/9864f10dcddfb04747b74560cb683cd9e6b866a0) ([PR 207](https://github.com/sandialabs/sceptre-phenix-apps/pull/207))

### 🐛 Bug Fixes

- _(harden)_ name WildcardPattern in full [_(313f5cc)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/313f5ccc84d31fce2f7b02f6c29bf431617201c3) ([PR 265](https://github.com/sandialabs/sceptre-phenix-apps/pull/265))

- _(harden)_ start a service that missed its logon [_(d180a1c)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/d180a1cde8ad63aa1fc948a4115b409ee7310340) ([PR 263](https://github.com/sandialabs/sceptre-phenix-apps/pull/263))

- _(mirror)_ let mirror targets send only their own ARP [_(28fb313)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/28fb313bf8568729905c30af36549dda3c945eea) ([PR 254](https://github.com/sandialabs/sceptre-phenix-apps/pull/254))

- _(harden)_ keep a domain controller's autologon [_(def8abb)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/def8abb2b74ec5cac05e7399762605be92dc4c70) ([PR 262](https://github.com/sandialabs/sceptre-phenix-apps/pull/262))

- _(mirror)_ let the tunnel split large packets [_(6658c19)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/6658c1969f8466a466fb91bc9de6424b3117abde) ([PR 259](https://github.com/sandialabs/sceptre-phenix-apps/pull/259))

- _(harden)_ hand over Windows passwords in a file [_(273c82a)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/273c82abaec9b7fb342a4b3f3a562de516776553) ([PR 261](https://github.com/sandialabs/sceptre-phenix-apps/pull/261))

- _(helics)_ wait for broker readiness instead of ping [_(a59a759)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/a59a7597743bbafc3026af6015027ba85cacc182) ([PR 115](https://github.com/sandialabs/sceptre-phenix-apps/pull/115))

- _(mirror)_ clear a killed start's port before adding it [_(092045c)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/092045c4d0f3942e7b8b1c444ba2bb8cc4b2ad8c) ([PR 253](https://github.com/sandialabs/sceptre-phenix-apps/pull/253))

- _(mirror)_ fail cleanup on a malformed mirror app status [_(6f62474)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/6f62474b00e271de314730e6db3bdaefc00bd242) ([PR 252](https://github.com/sandialabs/sceptre-phenix-apps/pull/252))

- _(helics)_ always enable root broker webserver [_(142309a)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/142309aa0fcf2cdee1964563b2990204b7c46941) ([PR 114](https://github.com/sandialabs/sceptre-phenix-apps/pull/114))

- _(mirror)_ give each experiment its own mirror subnet [_(cfedb4b)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/cfedb4b3c890a4d1394b8865ef48b203b32d249e) ([PR 227](https://github.com/sandialabs/sceptre-phenix-apps/pull/227))

- _(mirror)_ skip cleanup when the experiment has no mirror status [_(b170322)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/b1703226c6341f11d40bf6ae96351387d55b3b94) ([PR 242](https://github.com/sandialabs/sceptre-phenix-apps/pull/242))

- _(scorch/kafka)_ per-topic filters, growing CSV header, skip bad messages, int ports [_(95fbaa4)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/95fbaa42f7656a1369985136f97fa4533f6a9b50) ([PR 225](https://github.com/sandialabs/sceptre-phenix-apps/pull/225))

- _(mgmt_tap)_ name the tap after the VLAN alias, not the experiment [_(295fe55)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/295fe55d8adcc433ba9931e4bed7df789a0739f2) ([PR 238](https://github.com/sandialabs/sceptre-phenix-apps/pull/238))

- _(utils)_ treat a stream response as stale only when the file is there [_(8b2ec07)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/8b2ec0784358f0d7d4fc1845d473673aba6dbc55) ([PR 235](https://github.com/sandialabs/sceptre-phenix-apps/pull/235))

- _(scale)_ find the VM's NIC instead of expecting ens1 [_(d6f8ddd)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/d6f8ddda548cd1893e71ae3c20e87fc28448c24d) ([PR 234](https://github.com/sandialabs/sceptre-phenix-apps/pull/234))

- _(otsim)_ clients of a FEP poll what it serves downstream [_(dc9e048)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/dc9e04862c2a9b9ad96b248627bfbc2e084a6403) ([PR 222](https://github.com/sandialabs/sceptre-phenix-apps/pull/222))

- _(helics)_ key sub-brokers by resolved address, not the annotation's [_(f9c0c7b)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/f9c0c7b613b9049c60334d642765cb4d36bb6f8f) ([PR 223](https://github.com/sandialabs/sceptre-phenix-apps/pull/223))

- _(pcap)_ stop only the component's own captures, not the namespace's [_(786e9a4)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/786e9a4408d6fa0a3b73b7fd98ffdd3e0747c8f7) ([PR 221](https://github.com/sandialabs/sceptre-phenix-apps/pull/221))

- _(cc)_ judge Windows commands by exit code instead of STDERR [_(e48204c)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/e48204c054e004e7a564fb032d9a68eff9db039e) ([PR 210](https://github.com/sandialabs/sceptre-phenix-apps/pull/210))

- _(collector)_ check the iperf order after parsing the metadata [_(88643cc)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/88643cc0ea9f5d503207dcd65a23bf8e83099b2a) ([PR 215](https://github.com/sandialabs/sceptre-phenix-apps/pull/215))

- _(art)_ use self.mm and self.config, make the settle wait configurable [_(e2402f9)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/e2402f9ac4505dd8c278e54907d59497675aae9d) ([PR 208](https://github.com/sandialabs/sceptre-phenix-apps/pull/208))

- _(scorch)_ log multi-line cc commands on one line [_(12d33c1)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/12d33c1911165a199b757db87e786ca8a9190f0a) ([PR 213](https://github.com/sandialabs/sceptre-phenix-apps/pull/213))

- _(caldera)_ use self.mm, Final planner id, configurable poll interval [_(adca08a)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/adca08a20a0ea3c05361112077ae670d7f79d3e1) ([PR 207](https://github.com/sandialabs/sceptre-phenix-apps/pull/207))

- _(sceptre)_ stop restricting sshd to VLAN interface addresses [_(fd6a65c)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/fd6a65c4a4c3212930b3f6ae05f62d05d547a61a) ([PR 211](https://github.com/sandialabs/sceptre-phenix-apps/pull/211))

### 🚜 Refactor

- _(otsim)_ keep a FEP's downstream protocols in shared constants [_(236d6f3)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/236d6f3f64485e90ba8ff8768752c4f340068b61) ([PR 222](https://github.com/sandialabs/sceptre-phenix-apps/pull/222))

- _(caldera)_ rename pollSeconds to poll_seconds [_(e432da7)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/e432da786538446473ae7b51fffb5ef8777a4143) ([PR 207](https://github.com/sandialabs/sceptre-phenix-apps/pull/207))

### 📚 Documentation

- _(agents)_ correct the path filter of the Python workflow [_(1d561cb)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/1d561cb6ac52752ea133b1c3c706a396a78e9c78) ([PR 240](https://github.com/sandialabs/sceptre-phenix-apps/pull/240))

- _(contributing)_ branch names must not contain a slash [_(6226abd)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/6226abda4d1dc6a6cdb936e7b6c15a6fb5cfdeca) ([PR 211](https://github.com/sandialabs/sceptre-phenix-apps/pull/211))

- _(agents)_ point documentation references at sceptre-phenix [_(c27adea)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/c27adea6f374cbc49168cfc0b6643bde0f0d5666) ([PR 151](https://github.com/sandialabs/sceptre-phenix-apps/pull/151))

### 🧪 Testing

- _(utils)_ cover a stream recv after an exec reused the command ID [_(0a1f206)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/0a1f2061ccabebed3c4598e1b54af1d558357d52) ([PR 235](https://github.com/sandialabs/sceptre-phenix-apps/pull/235))

# [2026.10.30](https://github.com/sandialabs/sceptre-phenix-apps/compare/v2026.03.04...v2026.10.30) - 2026-10-30

### 🚀 Features

- _(scorch)_ validate tcpdump metadata with a pydantic model [_(8d28ace)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/8d28aced61d6b29ebbc58df7f90c00a21fc0295e) ([PR 168](https://github.com/sandialabs/sceptre-phenix-apps/pull/168))

- _(scorch)_ validate ssh metadata with a pydantic model [_(3734458)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/373445893e5791fec91f8aa5afa62dc43fb9574a) ([PR 170](https://github.com/sandialabs/sceptre-phenix-apps/pull/170))

- _(scorch)_ validate pcap metadata with a pydantic model [_(69c1d4b)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/69c1d4b044ea1ccba6672656747ba2043146320d) ([PR 167](https://github.com/sandialabs/sceptre-phenix-apps/pull/167))

- _(scorch)_ validate iperf metadata with a pydantic model [_(2dc256c)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/2dc256c9b930fc3ebc0ab6b80f33d9dc2b5b8c1d) ([PR 165](https://github.com/sandialabs/sceptre-phenix-apps/pull/165))

- _(scorch)_ validate qos metadata with a pydantic model [_(901dda0)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/901dda0ed9d3fe70b0caadab915b25afacaa151d) ([PR 176](https://github.com/sandialabs/sceptre-phenix-apps/pull/176))

- _(scorch)_ validate vmstats metadata with a pydantic model [_(362ba1b)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/362ba1bdbbcfa6165a8b81cc47b24cdbe2c02750) ([PR 175](https://github.com/sandialabs/sceptre-phenix-apps/pull/175))

- _(scorch)_ validate mm metadata with a pydantic model [_(9d7b3b8)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/9d7b3b86cf7129220e05a2c8168cb8cc43fdc0b0) ([PR 172](https://github.com/sandialabs/sceptre-phenix-apps/pull/172))

- _(scorch)_ validate erspan metadata with a pydantic model [_(9c14354)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/9c1435410ec230ff7c577268e371b80f030c5627) ([PR 171](https://github.com/sandialabs/sceptre-phenix-apps/pull/171))

- _(scorch)_ validate collector metadata with a pydantic model [_(dba68bb)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/dba68bbe3ba2c46a16ef5336aa651f843f695d01) ([PR 169](https://github.com/sandialabs/sceptre-phenix-apps/pull/169))

- _(scorch)_ providerdata pydantic metadata model [_(8c1ebd6)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/8c1ebd67b8b1931734561417ebe91b6fb0cd30d9) ([PR 177](https://github.com/sandialabs/sceptre-phenix-apps/pull/177))

- _(utils)_ add an mm_cc_filter context manager [_(add5d07)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/add5d0741a5d64b08e6e17afdc5c3008ee41ff34) ([PR 191](https://github.com/sandialabs/sceptre-phenix-apps/pull/191))

- _(scorch)_ validate hoststats metadata with a pydantic model [_(9d006b1)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/9d006b166dca0fb07b073510a421bcd17ce77756) ([PR 174](https://github.com/sandialabs/sceptre-phenix-apps/pull/174))

- _(scorch)_ validate disruption metadata with a pydantic model [_(cb73004)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/cb73004df2f9d1338996e06999bd8fc2e6db61a7) ([PR 164](https://github.com/sandialabs/sceptre-phenix-apps/pull/164))

- _(scorch)_ validate pipe metadata with a pydantic model [_(4bb5663)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/4bb5663788b97a43a57f0141fbc019f5af690233) ([PR 173](https://github.com/sandialabs/sceptre-phenix-apps/pull/173))

- _(ignition)_ linux gateway and client support [_(0910770)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/091077025db2a97b1a10bdbd915653c6acee742b) ([PR 184](https://github.com/sandialabs/sceptre-phenix-apps/pull/184))

- _(ignition)_ name tags after ot-sim devices and variables [_(14038c3)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/14038c3aa5a1e5fe97611ada3be7b3b57c164cb8) ([PR 184](https://github.com/sandialabs/sceptre-phenix-apps/pull/184))

- _(ignition)_ configurable DNP3 poll periods [_(74896ed)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/74896ed1aa579d398c4cf696e364aed3f9c6670e) ([PR 184](https://github.com/sandialabs/sceptre-phenix-apps/pull/184))

- _(ignition)_ analog output setpoint control from perspective [_(a9bff6c)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/a9bff6c536cdfc21339b4eabdb2f1093bc29d5d2) ([PR 184](https://github.com/sandialabs/sceptre-phenix-apps/pull/184))

- _(scorch)_ shared pydantic metadata validation base [_(e853af7)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/e853af7ba4823f1211e9406ff510a11ecd8473e1) ([PR 190](https://github.com/sandialabs/sceptre-phenix-apps/pull/190))

- _(otsim)_ apply helics scan-rate to fd-clients [_(b946a66)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/b946a66b1bf180d6fad6c50bee041becf8466a47) ([PR 182](https://github.com/sandialabs/sceptre-phenix-apps/pull/182))

- _(ignition)_ webdev api, psql historian [_(d1dcdf9)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/d1dcdf994e1e3549488b153d47cb562e5a09c19d) ([PR 141](https://github.com/sandialabs/sceptre-phenix-apps/pull/141))

- _(mgmt_tap)_ configurable bridge, defaulting to the experiment bridge [_(92145b9)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/92145b93ccd727e5eac50e60aee8823281bd6033) ([PR 142](https://github.com/sandialabs/sceptre-phenix-apps/pull/142))

- ignition app [_(b08f4ca)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/b08f4ca02aedeaa1393a7cc13942d2e4ecc65b5c) ([PR 133](https://github.com/sandialabs/sceptre-phenix-apps/pull/133))

- _(sceptre)_ pre-flight scenario validation with actionable errors [_(070e3ea)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/070e3eaee97709ce231bf0cd50b811b91156e597) ([PR 127](https://github.com/sandialabs/sceptre-phenix-apps/pull/127))

- updated autoscada outputs [_(3fce906)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/3fce906b02743743d22f29012b5f82d516f3df59) ([PR 119](https://github.com/sandialabs/sceptre-phenix-apps/pull/119))

- feat (scale app): add delays to generated VMs [_(f168cef)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/f168cefe1911c8a028ab81f6362051110958050b) ([PR 117](https://github.com/sandialabs/sceptre-phenix-apps/pull/117))

- _(otsim)_ add 3-phase distribution infrastructure for otsim app [_(3ec4848)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/3ec48489813e803d3da335037215f3f8d81a042d) ([PR 104](https://github.com/sandialabs/sceptre-phenix-apps/pull/104))

- _(scorch)_ add erspan and ssh scorch components [_(55ab58b)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/55ab58b13edacbd71499c46ccfb9aafb2a9bf6a9) ([PR 101](https://github.com/sandialabs/sceptre-phenix-apps/pull/101))

### 🐛 Bug Fixes

- _(snort)_ fail start when the interface is missing or snort exits [_(956a18d)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/956a18d7a896f50c70c862ade742c83d195b266f) ([PR 202](https://github.com/sandialabs/sceptre-phenix-apps/pull/202))

- _(utils)_ report empty cc output as "" instead of None [_(7c83ed1)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/7c83ed123c5579ea863641c123fe6de4a8849a6f) ([PR 194](https://github.com/sandialabs/sceptre-phenix-apps/pull/194))

- _(mgmt_tap)_ match the vlan alias case-insensitively [_(c95fd35)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/c95fd3522d707b94cdf0a3da59902cac684cdbe7) ([PR 199](https://github.com/sandialabs/sceptre-phenix-apps/pull/199))

- stop scenario metadata from reaching shells and host commands [_(48dc7c2)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/48dc7c2064c1046473ed441b343dd053061738af) ([PR 155](https://github.com/sandialabs/sceptre-phenix-apps/pull/155))

- _(utils)_ raise from connect_elastic instead of exiting [_(612f6db)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/612f6db84c2e4e211fb6206db2b94270583160c9) ([PR 192](https://github.com/sandialabs/sceptre-phenix-apps/pull/192))

- _(sceptre)_ match the mgmt vlan case-insensitively everywhere [_(d3016c3)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/d3016c31e08e28279931807e29c436f7c42001d2) ([PR 158](https://github.com/sandialabs/sceptre-phenix-apps/pull/158))

- _(cc)_ parse cc responses by header line [_(2fdd62f)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/2fdd62fd23d6e8537734d7475877fb0101193e81) ([PR 183](https://github.com/sandialabs/sceptre-phenix-apps/pull/183))

- _(otsim)_ honor app-level infrastructure for fd-servers [_(6009fe2)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/6009fe2567ce05a225d29b97b2786a62b0f23288) ([PR 181](https://github.com/sandialabs/sceptre-phenix-apps/pull/181))

- _(cc)_ make mm cc command parsing to resilient to header changes [_(89b2e60)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/89b2e608c4f3ee5a19e6df78a74054302a9a1680) ([PR 157](https://github.com/sandialabs/sceptre-phenix-apps/pull/157))

- _(scorch)_ leave a component's own config alone without a metadata model [_(03f41ee)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/03f41ee27868155395c2ec61ae41e1b10e88702f) ([PR 190](https://github.com/sandialabs/sceptre-phenix-apps/pull/190))

- _(otsim)_ don't crash on a DNP3 master without scan-rate [_(04a4b8a)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/04a4b8a8e4498922594751400086a4b01c32a836) ([PR 182](https://github.com/sandialabs/sceptre-phenix-apps/pull/182))

- _(scale)_ isolate wind rootfs from shared replay data [_(eea07bb)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/eea07bb98b1ab9c1e7503ef0c60c047a86fa4ae7) ([PR 185](https://github.com/sandialabs/sceptre-phenix-apps/pull/185))

- _(scale)_ support reproducible wind turbine deployments [_(905a288)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/905a288b1689033269a23ed83571cd764ba6ecb3) ([PR 185](https://github.com/sandialabs/sceptre-phenix-apps/pull/185))

- validate hostnames and paths built from scenario metadata [_(c83c035)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/c83c0354ed9aeed429dabf076be42d3230f15c50) ([PR 154](https://github.com/sandialabs/sceptre-phenix-apps/pull/154))

- _(deps)_ raise Mako and requests floors past known advisories [_(e4a6da4)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/e4a6da42c321343fce154b93c4f82f78058953e4) ([PR 152](https://github.com/sandialabs/sceptre-phenix-apps/pull/152))

- _(make)_ restore the root install target and the Go default goal [_(dbafa3e)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/dbafa3e884b2474bb4c9fc4d16f325a63730ac7c) ([PR 146](https://github.com/sandialabs/sceptre-phenix-apps/pull/146))

- _(sceptre)_ stop later PowerWorld providers clobbering hil_tags and objects.txt [_(6a2713d)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/6a2713da01101cc6af361e2f9fccd3358360bec5) ([PR 139](https://github.com/sandialabs/sceptre-phenix-apps/pull/139))

- _(sceptre)_ normalise the SunSpec infrastructure key [_(fbdf04e)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/fbdf04e23c02973075d7b2de4e3f42bf6da85c04) ([PR 137](https://github.com/sandialabs/sceptre-phenix-apps/pull/137))

- _(sceptre)_ fep config fix [_(ae90e3b)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/ae90e3b86eb5c8f1339a489acf158afb5baa9995) ([PR 126](https://github.com/sandialabs/sceptre-phenix-apps/pull/126))

- fix(mm): add additional checks and safety [_(9260c1e)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/9260c1e51353237c9d68a204b811f89ba73cd02a) ([PR 122](https://github.com/sandialabs/sceptre-phenix-apps/pull/122))

- _(sceptre)_ add dynamic index for toggle buttons [_(92c1e8c)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/92c1e8c5fd48b5da2c333aad26d13803d7e25e9d) ([PR 120](https://github.com/sandialabs/sceptre-phenix-apps/pull/120))

- _(mm)_ add stability for mm commands across hosts [_(7b9036d)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/7b9036dac5b9b934ebe6d5fd3cef0588d2fee0d2) ([PR 110](https://github.com/sandialabs/sceptre-phenix-apps/pull/110))

- _(otsim)_ fix incorrect dictionary nesting for 3-phase infrastructure [_(19b9c29)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/19b9c291522f0bed7100c3e9580ca0874aaa89a8)

- _(scorch)_ allow multi-line logs and send to UI [_(d68b379)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/d68b3790a6ede20fdc21611eae9cc9815fa58874) ([PR 103](https://github.com/sandialabs/sceptre-phenix-apps/pull/103))

- _(mirror)_ don't return error on success [_(b09596e)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/b09596e760bf12138344f11e6b3505478ba158d0) ([PR 100](https://github.com/sandialabs/sceptre-phenix-apps/pull/100))

- _(scorch)_ removing depreciated self.print and self.eprint [_(f0f11d0)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/f0f11d0100f6aac90c506d538507eae309a3bbc4) ([PR 99](https://github.com/sandialabs/sceptre-phenix-apps/pull/99))

### 🚜 Refactor

- _(apps)_ share experiment lookups through ExperimentBase [_(16f3cb1)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/16f3cb1460c09452df42f9e7dd06b0b67a827f40) ([PR 195](https://github.com/sandialabs/sceptre-phenix-apps/pull/195))

- build paths with pathlib instead of os.path [_(c5c523a)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/c5c523a74170c941a84f60db5b5dc42c6cdb514f) ([PR 153](https://github.com/sandialabs/sceptre-phenix-apps/pull/153))

- _(sceptre)_ make register numbering state per-config, not class-level [_(58a49f2)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/58a49f2c3d493cb04b7e17486d46b1c5d85be7ca) ([PR 140](https://github.com/sandialabs/sceptre-phenix-apps/pull/140))

- _(sceptre)_ split the monolithic app.py into stage and handler modules [_(ae56458)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/ae5645804aa4ac05c3b15f068b374dc51c0d4a90) ([PR 127](https://github.com/sandialabs/sceptre-phenix-apps/pull/127))

### 📚 Documentation

- _(snort)_ troubleshooting row for a rejected sniffInterface [_(0718913)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/0718913be47513eea80558db49fed78b9e1fdfa7) ([PR 202](https://github.com/sandialabs/sceptre-phenix-apps/pull/202))

- _(agents)_ record the maintainer's review rules [_(4b45253)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/4b4525322df08d34a09084635f96f51d8c37cc48) ([PR 179](https://github.com/sandialabs/sceptre-phenix-apps/pull/179))

- _(utils)_ correct the cc filter name= note on mm_cc_filter_vm [_(b23a0eb)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/b23a0eb9e708d9ad01481218884bd6a62d113e10) ([PR 193](https://github.com/sandialabs/sceptre-phenix-apps/pull/193))

- _(agents)_ keep README troubleshooting tables in step with logs [_(a72b1a5)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/a72b1a5022800b3346b5d7fd7111785fcd84f593) ([PR 190](https://github.com/sandialabs/sceptre-phenix-apps/pull/190))

- add AGENTS.md agent instructions [_(dce740a)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/dce740a2f676d14a5c28c6f070d2d06206a80836) ([PR 128](https://github.com/sandialabs/sceptre-phenix-apps/pull/128))

- _(sceptre)_ README for the app, changelog entry, testing helper notes [_(8abf685)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/8abf6857db235971e1a3db5a6f35532174aa8d24) ([PR 127](https://github.com/sandialabs/sceptre-phenix-apps/pull/127))

### 🧪 Testing

- _(ignition)_ expect app-level infrastructure on fd-server points [_(6f7b692)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/6f7b692e6545c5d4df928c46482ff0fcc4816342) ([PR 184](https://github.com/sandialabs/sceptre-phenix-apps/pull/184))

- _(utils)_ replace obsolete router hostname fixture in cc locate tests [_(ad5150a)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/ad5150a878628f6ba568a865746a51724ab356cd) ([PR 148](https://github.com/sandialabs/sceptre-phenix-apps/pull/148))

- _(sceptre)_ second PowerWorld provider in the golden scenario [_(b57b282)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/b57b282d53cfb8d78da1b50db996744a7b9f6f83) ([PR 139](https://github.com/sandialabs/sceptre-phenix-apps/pull/139))

- _(sceptre)_ golden characterization test and unit tests for the split app [_(2312e36)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/2312e369f1b4b4e714c77204caf43e68a291e880) ([PR 127](https://github.com/sandialabs/sceptre-phenix-apps/pull/127))

- autogen appbase methods, clarify test/README [_(6bbc7d4)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/6bbc7d481c506f17df320add0d378695b21a8632) ([PR 108](https://github.com/sandialabs/sceptre-phenix-apps/pull/108))

- add mock for app testing [_(6bd9aec)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/6bd9aec21a69534b216b235daf738c36cc5cb699) ([PR 108](https://github.com/sandialabs/sceptre-phenix-apps/pull/108))

### 🧹 Chore

- _(ci)_ add releasaurus to automate release and changelog [_(e4b8744)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/e4b8744aaa47e2aac3cdac4465339f90d76bcfb1) ([PR 198](https://github.com/sandialabs/sceptre-phenix-apps/pull/198))

- _(gitignore)_ ignore the local beads tracker [_(14d7b31)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/14d7b311717b60c33e3da617211d9abd23c8d77b) ([PR 163](https://github.com/sandialabs/sceptre-phenix-apps/pull/163))

- _(ci)_ type-check the Python code with mypy [_(545b14b)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/545b14bc48262d7f91754644b7f417d5b33279a6) ([PR 161](https://github.com/sandialabs/sceptre-phenix-apps/pull/161))

- _(deps)_ raise the lxml floor to 6.0.2 [_(0ad0ec1)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/0ad0ec1c372df33ae16687c3b64c51d17692ed8f) ([PR 159](https://github.com/sandialabs/sceptre-phenix-apps/pull/159))

- add CODEOWNERS [_(6a3815e)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/6a3815e70abbc0625275e4e6dfae12c60864da01) ([PR 189](https://github.com/sandialabs/sceptre-phenix-apps/pull/189))

- _(sceptre)_ remove the unused SunSpec protocol [_(3b6ba4b)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/3b6ba4bff7d3e61eaaafd8ef80729e235a60488e) ([PR 156](https://github.com/sandialabs/sceptre-phenix-apps/pull/156))

- _(ci)_ update GitHub Actions and address zizmor findings [_(d4943de)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/d4943de772b8255c0308e9bbeb271aa4a711896f) ([PR 149](https://github.com/sandialabs/sceptre-phenix-apps/pull/149))

- _(gitignore)_ ignore AI coding assistant artifacts [_(9a8e818)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/9a8e8183430691373e744fc2e402c39a0f8e88cb) ([PR 147](https://github.com/sandialabs/sceptre-phenix-apps/pull/147))

- _(sceptre)_ remove the dead reg_config manual register-map path [_(a773283)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/a773283452a0345f0d11399c1fa59d4b2232e6c8) ([PR 138](https://github.com/sandialabs/sceptre-phenix-apps/pull/138))

- _(python)_ remove unused packaging scripts [_(82cd56b)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/82cd56b40f7cb94b187aad65f87d14e0cdaf2b18) ([PR 129](https://github.com/sandialabs/sceptre-phenix-apps/pull/129))

- _(art)_ add error return for linter [_(23fd736)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/23fd73689162fc789d3a595b51ef7f8371d84a91) ([PR 110](https://github.com/sandialabs/sceptre-phenix-apps/pull/110))

- update editorconfig [_(1654854)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/165485424942f13d77157ee758473a3dc8b7dc29) ([PR 111](https://github.com/sandialabs/sceptre-phenix-apps/pull/111))

### ⏩ CI/CD

- skip the phenix dispatch on forks [_(1a2cf35)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/1a2cf357129804a2f97a19bff433477efae24c75) ([PR 145](https://github.com/sandialabs/sceptre-phenix-apps/pull/145))

- align issue and PR templates [_(96ae9d6)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/96ae9d608bd01d6bcae6ebfa363250830b7dbe79) ([PR 143](https://github.com/sandialabs/sceptre-phenix-apps/pull/143))

### ⚙️ Miscellaneous Tasks

- initial commit of mgmt_tap [_(dddfd7a)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/dddfd7a85f581323bb7e7fdb5df331b832f576ab) ([PR 118](https://github.com/sandialabs/sceptre-phenix-apps/pull/118))

- Updated Readme.md and added notes to art.py [_(7b76567)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/7b7656702c341f2580b4866f00d83e11aeca86d7) ([PR 105](https://github.com/sandialabs/sceptre-phenix-apps/pull/105))

- Added json log path for windows with fallback to [_(937628e)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/937628e8914f5c105ec2153348197fa6f6c362bd) ([PR 105](https://github.com/sandialabs/sceptre-phenix-apps/pull/105))

- Reworked art.py [_(4e98692)_](https://github.com/sandialabs/sceptre-phenix-apps/commit/4e986929b79f067a1dad6099b04b08a115bd1aeb) ([PR 105](https://github.com/sandialabs/sceptre-phenix-apps/pull/105))

## Before automated releases

Release notes above this section are generated from the Conventional Commit
subjects on `main` when each release is made. The notes below were written by
hand before releases were automated.

## [2.0.0] - 2026-03-04

### Changed
- **Logging**: Updated `AppBase` to enforce the new App Contract, emitting structured JSON logs to `stderr` for aggregation by the Core daemon.
- **Error Handling**: `AppBase` now captures full tracebacks in a structured `traceback` field using `logger.exception` instead of printing raw text to stderr.
- **Scale App**: Disabled `rich` progress bars on stderr during production runs to prevent JSON log corruption.
- **Helics App**: Replaced `sys.exit(1)` with exceptions to ensure proper JSON error logging.
- **Scorch App**: Replaced `sys.exit(1)` with exceptions to ensure JSON status files are written on failure.
- **Scorch App**: Removed raw stdout/stderr printing. All logs now go to `stderr` as structured JSON.
- **Scorch App**: Fixed internal log capturing for status files by using a custom log sink instead of monkey-patching `logger.log`.
- **Build System**: Standardized Makefiles with consistent targets (`help`, `all`, `test`, `lint`, `format`, `clean`) and improved help output.
- **Mirror App**: Refactored `main.go` to reduce complexity and improve testability.
- **Mirror App**: Fixed linting errors and updated to use `log/slog` for structured logging.
- **Go**: Updated Go version requirement to 1.24.

## [1.0.0]

### Added
- **New `scale` Application**: A new Phenix app (`phenix-app-scale`) designed for high-volume, large-scale simulations using a plugin architecture.
- **`scale` App Plugins**:
  - **`builtin` Plugin**: For generic infrastructure scaling. Supports direct VM counts (`count`) and calculated VM counts based on container density (`containers` and `containers_per_node`).
  - **`wind_turbine` Plugin**: A domain-specific plugin to simulate wind farms using OT-Sim. It automatically generates the 6-container architecture for each turbine and handles all internal configuration (Modbus, DNP3, Logic).
- **Comprehensive Documentation**:
  - Added `README.md` files for the `scale` app and each of its plugins (`builtin`, `wind_turbine`).
  - Included diagrams to visualize application and plugin architectures.
  - Added detailed instructions for testing and performing dry-runs.
- **Unit and Integration Tests**:
  - Added extensive `pytest` tests for the new `scale` app and its plugins.
  - Added tests for the refactored `AppBase` class.
- **Makefile `dry-run` Target**: Added a new `make dry-run` target to easily test the `scale` app's configuration and post-start stages with sample input files.
- **Dev Dependencies**: Added `pytest-mock` to support advanced unit testing patterns.
- **Migration Guide**: Created `docs/app_migration_guide.md` to assist developers in updating existing apps to the new `AppBase` structure.

### Changed
- **`AppBase` Refactoring (Breaking Change)**:
  - The `AppBase.__init__` constructor now handles argument parsing and reading experiment data from `stdin`, simplifying app initialization.
  - A new `AppBase.main()` class method is now the standard entry point for all Phenix apps, reducing boilerplate code in `__main__.py` files.
  - All existing apps (`sceptre`, `wind_turbine`, etc.) have been updated to conform to this new pattern.

### Deprecated
- The standalone `phenix-app-wind-turbine` is now deprecated. All of its functionality has been migrated to the `scale` app's `wind_turbine` plugin, which offers superior scalability and configuration management.

## [0.2.0]

- Initial release with various applications including `sceptre`, `helics`, and `ot-sim`.
